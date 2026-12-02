"""Integration fixtures: PostgreSQL only, with an explicit disposable database guard."""

import importlib
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

test_database_url = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
if not test_database_url:
    raise pytest.UsageError(
        "Set TEST_DATABASE_URL to a dedicated PostgreSQL database named ambu_test. "
        "Use docker-compose.test.yml for an isolated test database."
    )

database_url = make_url(test_database_url)
if database_url.get_backend_name() != "postgresql" or database_url.database != "ambu_test":
    raise pytest.UsageError(
        "Refusing destructive test setup: PostgreSQL database must be named ambu_test."
    )

# The application constructs its engine at import time, after this explicit guard.
os.environ["DATABASE_URL"] = test_database_url


@pytest.fixture
def database():
    """Only application tables inside the disposable ambu_test database are reset."""
    db_module = importlib.import_module("app.database")
    importlib.import_module("app.models")
    db_module.Base.metadata.drop_all(bind=db_module.engine)
    db_module.Base.metadata.create_all(bind=db_module.engine)
    yield db_module
    db_module.Base.metadata.drop_all(bind=db_module.engine)


@pytest.fixture
def client(database):
    application = importlib.import_module("app.main").app
    application.dependency_overrides.clear()
    with TestClient(application) as test_client:
        yield test_client
    application.dependency_overrides.clear()


@pytest.fixture
def ambulance_payload():
    return {"vehicle_code": "FIC-001", "city": "Ville Fictive A"}
