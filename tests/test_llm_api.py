from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import app


def _require_production_llm_configured():
    settings = load_settings()
    assert settings.anthropic_api_key_configured, (
        "ANTHROPIC_API_KEY is required for production LLM tests"
    )


def test_llm_chat_calls_real_minimax_api():
    _require_production_llm_configured()

    response = TestClient(app).post(
        "/api/llm/chat",
        json={"message": "请用一句话回复：后端 MiniMax 对话接口连通性测试。"},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["provider"] == "minimax"
    assert isinstance(payload["text"], str)
    assert payload["text"].strip()


def test_llm_tool_demo_calls_real_minimax_tool_use():
    _require_production_llm_configured()

    response = TestClient(app).post(
        "/api/llm/tool-demo",
        json={"message": "请调用 get_weather 工具查询杭州天气，然后用一句话总结。"},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["ok"] is True
    assert payload["provider"] == "minimax"
    assert payload["tool_called"] is True
    assert payload["tool_name"] == "get_weather"
    assert isinstance(payload["tool_input"], dict)
    assert payload["tool_result"].strip()
    assert payload["final_text"].strip()
