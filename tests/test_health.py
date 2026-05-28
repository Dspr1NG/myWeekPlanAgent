from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_ok():
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "my-week-plan-agent"
    assert payload["llm"]["provider"] == "minimax"
    assert payload["llm"]["protocol"] == "anthropic-compatible"
