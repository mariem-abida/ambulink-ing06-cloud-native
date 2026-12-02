"""Real PostgreSQL API integration tests; every vehicle and city is fictional."""

import importlib
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError


def parse_timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_with_postgresql(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_failure_does_not_break_liveness(client):
    db_module = importlib.import_module("app.database")
    application = importlib.import_module("app.main").app

    class UnavailableSession:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT 1", {}, Exception("fictional outage"))

    def unavailable_database():
        yield UnavailableSession()

    application.dependency_overrides[db_module.get_db] = unavailable_database
    response = client.get("/ready")
    assert response.status_code == 503
    assert "fictional outage" not in response.text
    assert client.get("/health").status_code == 200


def test_create_and_retrieve_ambulance(client, ambulance_payload):
    response = client.post("/ambulances", json=ambulance_payload)
    assert response.status_code == 201
    ambulance = response.json()
    assert UUID(ambulance["id"])
    assert ambulance["vehicle_code"] == "FIC-001"
    assert ambulance["city"] == "Ville Fictive A"
    assert ambulance["status"] == "AVAILABLE"
    created = parse_timestamp(ambulance["created_at"])
    updated = parse_timestamp(ambulance["updated_at"])
    assert created.utcoffset().total_seconds() == 0
    assert updated.utcoffset().total_seconds() == 0
    assert updated >= created
    assert response.headers["location"].endswith(f"/ambulances/{ambulance['id']}")
    retrieved = client.get(f"/ambulances/{ambulance['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json() == ambulance


def test_input_normalization(client):
    response = client.post(
        "/ambulances", json={"vehicle_code": "  fic-002  ", "city": "  Ville Fictive B  "}
    )
    assert response.status_code == 201
    assert response.json()["vehicle_code"] == "FIC-002"
    assert response.json()["city"] == "Ville Fictive B"


def test_create_with_explicit_status(client, ambulance_payload):
    response = client.post("/ambulances", json={**ambulance_payload, "status": "MAINTENANCE"})
    assert response.status_code == 201
    assert response.json()["status"] == "MAINTENANCE"


def test_empty_page(client):
    response = client.get("/ambulances")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_pagination_is_stable_and_total_is_unpaginated(client):
    identifiers = []
    for index in range(5):
        response = client.post(
            "/ambulances",
            json={"vehicle_code": f"FIC-{index:03d}", "city": "Ville Fictive C"},
        )
        assert response.status_code == 201
        identifiers.append(response.json()["id"])
    response = client.get("/ambulances", params={"offset": 1, "limit": 2})
    assert response.status_code == 200
    page = response.json()
    assert page["total"] == 5
    assert page["limit"] == 2
    assert page["offset"] == 1
    assert [item["id"] for item in page["items"]] == identifiers[1:3]
    assert client.get("/ambulances?offset=1&limit=2").json() == page
    beyond = client.get("/ambulances?offset=100&limit=2").json()
    assert beyond["items"] == []
    assert beyond["total"] == 5


@pytest.mark.parametrize("status", ["AVAILABLE", "ON_MISSION", "MAINTENANCE"])
def test_status_update(client, ambulance_payload, status):
    created = client.post("/ambulances", json=ambulance_payload).json()
    response = client.patch(f"/ambulances/{created['id']}/status", json={"status": status})
    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == status
    assert updated["id"] == created["id"]
    assert updated["created_at"] == created["created_at"]
    assert parse_timestamp(updated["updated_at"]) >= parse_timestamp(created["updated_at"])
    assert client.get(f"/ambulances/{created['id']}").json() == updated


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"vehicle_code": "FIC-001"},
        {"city": "Ville Fictive A"},
        {"vehicle_code": "AB", "city": "Ville Fictive A"},
        {"vehicle_code": "A" * 33, "city": "Ville Fictive A"},
        {"vehicle_code": "FIC SPACE", "city": "Ville Fictive A"},
        {"vehicle_code": "FIC/001", "city": "Ville Fictive A"},
        {"vehicle_code": "FIC-001", "city": " "},
        {"vehicle_code": "FIC-001", "city": "A"},
        {"vehicle_code": "FIC-001", "city": "A" * 81},
        {"vehicle_code": 1234, "city": "Ville Fictive A"},
        {"vehicle_code": "FIC-001", "city": None},
        {"vehicle_code": "FIC-001", "city": "Ville Fictive A", "status": "INVALID"},
        {"vehicle_code": "FIC-001", "city": "Ville Fictive A", "unknown": True},
        {"vehicle_code": "FIC-001", "city": "Ville Fictive A", "id": str(uuid4())},
    ],
)
def test_create_rejects_invalid_input(client, payload):
    assert client.post("/ambulances", json=payload).status_code == 422
    assert client.get("/ambulances").json()["total"] == 0


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "limit=abc"])
def test_rejects_invalid_pagination(client, query):
    assert client.get(f"/ambulances?{query}").status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"status": "available"},
        {"status": None},
        {"status": "INVALID"},
        {"status": "AVAILABLE", "city": "Autre ville fictive"},
    ],
)
def test_status_update_rejects_invalid_input(client, ambulance_payload, payload):
    created = client.post("/ambulances", json=ambulance_payload).json()
    assert client.patch(f"/ambulances/{created['id']}/status", json=payload).status_code == 422
    assert client.get(f"/ambulances/{created['id']}").json()["status"] == "AVAILABLE"


def test_unknown_identifiers(client):
    identifier = uuid4()
    assert client.get(f"/ambulances/{identifier}").status_code == 404
    assert (
        client.patch(f"/ambulances/{identifier}/status", json={"status": "ON_MISSION"}).status_code
        == 404
    )


def test_malformed_identifiers(client):
    assert client.get("/ambulances/not-a-uuid").status_code == 422
    assert (
        client.patch("/ambulances/not-a-uuid/status", json={"status": "ON_MISSION"}).status_code
        == 422
    )


def test_duplicate_vehicle_code_returns_conflict_and_session_recovers(client, ambulance_payload):
    first = client.post("/ambulances", json=ambulance_payload)
    assert first.status_code == 201
    duplicate = client.post(
        "/ambulances", json={**ambulance_payload, "vehicle_code": "  fic-001  "}
    )
    assert duplicate.status_code == 409
    assert "INSERT" not in duplicate.text
    assert client.get("/ambulances").json()["total"] == 1
    next_vehicle = client.post("/ambulances", json={**ambulance_payload, "vehicle_code": "FIC-002"})
    assert next_vehicle.status_code == 201
    assert client.get("/ambulances").json()["total"] == 2


def test_seed_is_repeatable_and_preserves_rows(database):
    seed_demo = importlib.import_module("app.seed").seed_demo
    ambulance_model = importlib.import_module("app.models").Ambulance
    with database.SessionLocal() as session:
        inserted = seed_demo(session)
        assert inserted > 0
        total_before = session.scalar(select(func.count()).select_from(ambulance_model))
        assert total_before == inserted
        identifiers_before = set(session.scalars(select(ambulance_model.id)).all())
        assert seed_demo(session) == 0
        assert session.scalar(select(func.count()).select_from(ambulance_model)) == total_before
        assert set(session.scalars(select(ambulance_model.id)).all()) == identifiers_before
