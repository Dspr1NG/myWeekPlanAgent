from __future__ import annotations

from fastapi import FastAPI

from app.api.amap import router as amap_router
from app.api.llm import router as llm_router
from app.api.plans import router as plans_router
from app.config import load_settings


app = FastAPI(title="My Week Plan Agent", version="0.1.0")
app.include_router(llm_router)
app.include_router(amap_router)
app.include_router(plans_router)


@app.get("/api/health")
def health() -> dict[str, object]:
    settings = load_settings()
    return {
        "status": "ok",
        "service": "my-week-plan-agent",
        "llm": {
            "provider": "minimax",
            "protocol": "anthropic-compatible",
            "base_url": settings.anthropic_base_url,
            "model": settings.minimax_model,
            "api_key_configured": settings.anthropic_api_key_configured,
        },
        "amap": {
            "base_url": settings.amap_base_url,
            "api_key_configured": settings.amap_key_configured,
        },
    }
