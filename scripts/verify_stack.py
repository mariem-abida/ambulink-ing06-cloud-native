"""Real HTTP, outage, persistence and restore checks in an isolated disposable stack.

Requires Docker Compose and Python 3.11+. Never touches the default demo project.
The only deleted Docker resources belong to a newly generated validation project.
"""

import json
import os
import re
import secrets
import socket
import subprocess
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    project = f"ambulink-validation-{uuid4().hex[:12]}"
    if not re.fullmatch(r"ambulink-validation-[a-f0-9]{12}", project):
        raise RuntimeError("Refusing an unexpected validation project name")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    checks: list[str] = []

    def record(message: str) -> None:
        checks.append(message)
        print(f"PASS: {message}", flush=True)

    (ROOT / "work").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="validation-", dir=ROOT / "work") as temporary:
        env_file = Path(temporary) / ".env"
        env_file.write_text(
            f"DB_NAME=ambulink\nDB_USER=ambulink\nDB_PASSWORD={secrets.token_hex(32)}\n"
            f"DB_ADMIN_PASSWORD={secrets.token_hex(32)}\nAPI_PORT={port}\n",
            encoding="utf-8",
        )
        command = [
            "docker",
            "compose",
            "-f",
            str(ROOT / "docker-compose.yml"),
            "--env-file",
            str(env_file),
            "-p",
            project,
        ]
        # Shell variables take precedence over --env-file; keep this test isolated.
        child_env = os.environ.copy()
        for key in ("DB_NAME", "DB_USER", "DB_PASSWORD", "DB_ADMIN_PASSWORD", "API_PORT"):
            child_env.pop(key, None)

        def compose(*args: str, input_text: str | None = None) -> str:
            print("docker compose " + " ".join(args), flush=True)
            result = subprocess.run(
                [*command, *args],
                cwd=ROOT,
                env=child_env,
                input=input_text,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=900,
            )
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
            return result.stdout.strip()

        def request(path: str, method: str = "GET", body: dict | None = None) -> tuple:
            payload = json.dumps(body).encode() if body is not None else None
            req = Request(
                f"http://127.0.0.1:{port}{path}",
                data=payload,
                method=method,
                headers={"Content-Type": "application/json"},
            )
            try:
                with urlopen(req, timeout=10) as response:
                    return response.status, json.load(response)
            except HTTPError as exc:
                return exc.code, json.load(exc)

        def wait_status(path: str, expected: int) -> None:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                try:
                    if request(path)[0] == expected:
                        return
                except (URLError, TimeoutError, ConnectionError):
                    pass
                time.sleep(1)
            raise AssertionError(f"{path} did not return HTTP {expected}")

        try:
            compose("up", "--build", "-d", "--wait", "--wait-timeout", "120")
            assert request("/health") == (200, {"status": "ok"})
            assert request("/ready") == (200, {"status": "ready"})
            record("Liveness and PostgreSQL readiness over real HTTP")
            assert compose("exec", "-T", "api", "id", "-u") == "10001"
            record("API runs as non-root UID 10001")
            role = compose(
                "exec",
                "-T",
                "db",
                "psql",
                "-U",
                "ambulink",
                "-d",
                "ambulink",
                "-Atc",
                "SELECT rolsuper::text || ',' || rolcreatedb::text || ',' || rolcreaterole::text "
                "FROM pg_roles WHERE rolname = current_user",
            )
            assert role == "false,false,false", role
            record("Application database role has no administrative privileges")
            db_id = compose("ps", "-q", "db")
            published = subprocess.run(
                ["docker", "inspect", "--format", "{{json .HostConfig.PortBindings}}", db_id],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            ).stdout.strip()
            assert json.loads(published) in ({}, None)
            record("PostgreSQL has no published host port")

            payload = {"vehicle_code": "CHECK-FICT-001", "city": "Ville-Fictive-Validation"}
            code, created = request("/ambulances", "POST", payload)
            assert code == 201, created
            identifier = str(UUID(created["id"]))
            assert request(f"/ambulances/{identifier}") == (200, created)
            assert request("/ambulances", "POST", payload)[0] == 409
            assert request("/ambulances", "POST", {"vehicle_code": "!", "city": " "})[0] == 422
            assert request(f"/ambulances/{uuid4()}")[0] == 404
            assert request("/ambulances?limit=1&offset=0")[1]["total"] == 1
            record("Create, retrieve, pagination, duplicate, validation and missing ID")
            code, saved = request(
                f"/ambulances/{identifier}/status", "PATCH", {"status": "ON_MISSION"}
            )
            assert code == 200 and saved["status"] == "ON_MISSION"
            first = compose("exec", "-T", "api", "python", "-m", "app.seed")
            second = compose("exec", "-T", "api", "python", "-m", "app.seed")
            assert first.endswith(": 3") and second.endswith(": 0"), (first, second)
            assert request("/ambulances")[1]["total"] == 4
            record("Status update and reproducible idempotent fictional seed (3 then 0)")

            compose("stop", "db")
            wait_status("/ready", 503)
            assert request("/health")[0] == 200
            assert request("/ambulances")[0] == 503
            record("Real database outage: readiness and data return 503, liveness stays 200")
            compose("up", "-d", "--wait", "--wait-timeout", "120")
            assert request(f"/ambulances/{identifier}") == (200, saved)
            record("API recovers after PostgreSQL returns")

            compose("restart", "db", "api")
            wait_status("/ready", 200)
            assert request(f"/ambulances/{identifier}") == (200, saved)
            record("PostgreSQL data persists after both containers restart")
            original_container = compose("ps", "-q", "db")
            compose("down")
            compose("up", "-d", "--wait", "--wait-timeout", "120")
            assert compose("ps", "-q", "db") != original_container
            assert request(f"/ambulances/{identifier}") == (200, saved)
            assert request("/ambulances")[1]["total"] == 4
            record("Named volume preserves IDs, status and timestamps after down/up recreation")

            compose(
                "exec",
                "-T",
                "db",
                "pg_dump",
                "-U",
                "ambulink",
                "-d",
                "ambulink",
                "-Fc",
                "-f",
                "/tmp/validation.dump",
            )
            compose(
                "exec",
                "-T",
                "db",
                "psql",
                "-U",
                "ambulink",
                "-d",
                "ambulink",
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                f"DELETE FROM ambulances WHERE id = '{identifier}'",
            )
            assert request(f"/ambulances/{identifier}")[0] == 404
            compose("stop", "api")
            compose(
                "exec",
                "-T",
                "db",
                "pg_restore",
                "-U",
                "ambulink",
                "-d",
                "ambulink",
                "--clean",
                "--if-exists",
                "--no-owner",
                "--exit-on-error",
                "/tmp/validation.dump",
            )
            compose("up", "-d", "--wait", "--wait-timeout", "120", "api")
            assert request(f"/ambulances/{identifier}") == (200, saved)
            assert request("/ambulances")[1]["total"] == 4
            record("Custom-format PostgreSQL backup restores deleted row and complete state")
        finally:
            compose("down", "-v", "--remove-orphans")
            print(f"Isolated validation stack removed: {project}", flush=True)

    report = {"validated_at_utc": datetime.now(UTC).isoformat(), "checks": checks}
    (ROOT / "work" / "stack-validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"SUCCESS: {len(checks)} real-stack checks passed.", flush=True)


if __name__ == "__main__":
    main()
