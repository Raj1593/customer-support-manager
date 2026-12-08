"""API tests using an isolated in-memory SQLite database."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base, get_db
from backend.main import app
from backend import model  # noqa: F401

TEST_ENGINE = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=TEST_ENGINE)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=TEST_ENGINE)


def sample_ticket():
    return {
        "customer_name": "Alex Customer",
        "subject": "Cannot log in",
        "description": "The sign-in page returns an error.",
        "priority": "High",
    }


def test_health(client):
    assert client.get("/health").json() == {"status": "healthy"}


def test_create_and_list_tickets(client):
    response = client.post("/tickets", json=sample_ticket())
    assert response.status_code == 201
    assert response.json()["status"] == "Open"
    assert response.json()["customer_name"] == "Alex Customer"
    listed = client.get("/tickets")
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_get_one_ticket(client):
    created = client.post("/tickets", json=sample_ticket()).json()
    response = client.get(f"/tickets/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_update_ticket(client):
    created = client.post("/tickets", json=sample_ticket()).json()
    response = client.put(f"/tickets/{created['id']}", json={"status": "Resolved"})
    assert response.status_code == 200
    assert response.json()["status"] == "Resolved"


def test_delete_ticket(client):
    created = client.post("/tickets", json=sample_ticket()).json()
    response = client.delete(f"/tickets/{created['id']}")
    assert response.status_code == 200
    assert client.get(f"/tickets/{created['id']}").status_code == 404


@pytest.mark.parametrize("method,path,payload", [
    ("get", "/tickets/9999", None),
    ("put", "/tickets/9999", {"status": "Resolved"}),
    ("delete", "/tickets/9999", None),
])
def test_nonexistent_ticket_returns_404(client, method, path, payload):
    response = getattr(client, method)(path, json=payload) if payload else getattr(client, method)(path)
    assert response.status_code == 404


def test_invalid_ticket_payload(client):
    response = client.post("/tickets", json={"customer_name": " ", "subject": "", "description": "x", "priority": "Urgent"})
    assert response.status_code == 422


def test_empty_update_is_rejected(client):
    created = client.post("/tickets", json=sample_ticket()).json()
    response = client.put(f"/tickets/{created['id']}", json={})
    assert response.status_code == 400
