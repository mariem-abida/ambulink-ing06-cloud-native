"""Generate private local demo passwords without overwriting configured values."""

import os
import secrets
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    destination = root / ".env"
    previous = destination.read_text(encoding="utf-8-sig") if destination.exists() else None
    content = previous if previous is not None else (root / ".env.example").read_text()
    if not any(line.startswith("DB_ADMIN_PASSWORD=") for line in content.splitlines()):
        content += "\nDB_ADMIN_PASSWORD=replace-with-local-admin-password\n"
    for placeholder in (
        "replace-with-local-random-password",
        "replace-with-local-admin-password",
    ):
        content = content.replace(placeholder, secrets.token_hex(32))
    if content == previous:
        print("Existing .env preserved; no value changed.")
        return
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
    print("Local .env configured; passwords are not displayed. Keep this file private.")


if __name__ == "__main__":
    main()
