from __future__ import annotations

from app.config import load_settings
from app.llm.base import LLMClient
from app.llm.minimax import MiniMaxClient


def get_llm_client() -> LLMClient:
    settings = load_settings()
    return MiniMaxClient(
        api_key=settings.anthropic_api_key,
        base_url=settings.anthropic_base_url,
        model=settings.minimax_model,
    )
