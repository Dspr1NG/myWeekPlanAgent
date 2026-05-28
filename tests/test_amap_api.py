from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import app


def _require_production_amap_configured():
    settings = load_settings()
    assert settings.amap_key_configured, "AMAP_KEY is required for production AMap tests"


def test_amap_weather_calls_real_api():
    _require_production_amap_configured()

    response = TestClient(app).get("/api/amap/weather", params={"city": "330100"})

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["weather"].strip() or payload["temperature"].strip()


def test_amap_search_child_activity_calls_real_api():
    _require_production_amap_configured()

    response = TestClient(app).get(
        "/api/amap/search-poi",
        params={"keyword": "儿童乐园", "city": "杭州"},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["count"] >= 1
    first = payload["pois"][0]
    assert first["name"].strip()
    assert first["address"].strip()
    assert first["location"].strip()


def test_amap_search_light_food_calls_real_api():
    _require_production_amap_configured()

    response = TestClient(app).get(
        "/api/amap/search-poi",
        params={"keyword": "轻食餐厅", "city": "杭州"},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["count"] >= 1


def test_amap_route_calls_real_api():
    _require_production_amap_configured()

    response = TestClient(app).get(
        "/api/amap/route",
        params={
            "origin": "120.155070,30.274085",
            "destination": "120.130663,30.259244",
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["distance_meters"] is not None or payload["duration_seconds"] is not None
