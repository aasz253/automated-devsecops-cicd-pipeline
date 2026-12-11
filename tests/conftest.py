import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    """Isolated app instance with a throwaway database per test."""
    settings = Settings(
        environment="development",
        database_path=str(tmp_path / "test.db"),
        # Low iterations keep the test suite fast; production default is 600k.
        password_hash_iterations=1_000,
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def registered_user(client):
    payload = {"email": "alice@example.com", "password": "correct-horse-battery"}
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201
    return payload
