from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_versioned_health_endpoint() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unversioned_health_endpoint_is_not_registered() -> None:
    response = client.get("/health")

    assert response.status_code == 404
