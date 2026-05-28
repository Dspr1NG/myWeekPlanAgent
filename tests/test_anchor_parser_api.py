from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import app


SAMPLE_QUERY = (
    "周六下午想带老婆和5岁孩子在杭州玩4个小时，别离家太远，"
    "最好孩子能玩，晚饭也顺便安排一下。"
)
SAMPLE_ORIGIN = "120.155070,30.274085"
SAMPLE_CITY = "杭州"


def _require_production_llm_configured():
    settings = load_settings()
    assert settings.anthropic_api_key_configured, (
        "ANTHROPIC_API_KEY is required for production Anchor Graph tests"
    )


def test_parse_anchor_calls_real_minimax_and_returns_anchor_graph():
    _require_production_llm_configured()

    response = TestClient(app).post(
        "/api/plans/parse-anchor",
        json={
            "query": SAMPLE_QUERY,
            "origin_location": SAMPLE_ORIGIN,
            "city": SAMPLE_CITY,
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["provider"] == "minimax"

    graph = payload["anchor_graph"]
    anchors = {anchor["id"]: anchor for anchor in graph["anchors"]}
    assert {"origin", "return", "activity", "dinner"}.issubset(anchors)

    assert graph["intent"] == "family_half_day_activity_with_dinner"
    assert graph["plan_mode"] == "activity_anchored"
    assert anchors["origin"]["location"] == SAMPLE_ORIGIN
    assert anchors["activity"]["category"] == "family_activity"
    assert anchors["dinner"]["category"] == "restaurant"
    assert anchors["dinner"]["near"] == "activity"
    assert graph["constraints"]["city"] == SAMPLE_CITY
    assert graph["constraints"]["participants"]["adults"] == 2
    assert graph["constraints"]["participants"]["children"][0]["age"] == 5
    assert graph["constraints"]["time"]["window"]["duration_minutes"] == 240
    assert graph["constraints"]["travel"]["max_one_way_minutes"] == 35
    assert graph["constraints"]["meal"]["required"] is True
    assert graph["defaults"]["activity_search_radius_meters"] == 8000
    assert graph["defaults"]["meal_search_radius_meters"] == 1500
    assert "specific_date" in graph["missing_fields"]
    assert graph["assumptions"]
