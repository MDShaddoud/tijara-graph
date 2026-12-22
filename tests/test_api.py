from fastapi.testclient import TestClient
from app.main import app



client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status" : "ok"}

def test_info_reports_version():
    response = client.get("/info")
    assert response.status_code == 200
    assert response.json()["version"] == "0.1.0"


def test_info_has_exactly_the_declared_fields():
    body = client.get("/info").json()
    assert set(body) == {"service", "version", "stage", "principle"}


def test_unknown_route_returns_404():
    response = client.get("/does-not-exist")
    assert response.status_code == 404

def test_post_to_health_is_rejected():
    response = client.post("/health")
    assert response.status_code == 405
    assert response.json() == {"detail": "Method Not Allowed"}
