from fastapi.testclient import TestClient

from app.main import app


def test_health_contract_is_preserved():
    response = TestClient(app).get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "mikrotik-manager-api"}
    assert response.headers.get("x-request-id")


def test_unknown_route_is_404():
    assert TestClient(app).get("/api/v1/not-a-route").status_code == 404
