from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.llm.factory import get_llm_client
from app.schemas.llm import ChatRequest, ChatResponse, ToolDemoRequest, ToolDemoResponse


router = APIRouter(prefix="/api/llm", tags=["llm"])


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    try:
        result = await get_llm_client().chat(req.message)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return ChatResponse(
        ok=True,
        text=result.text,
        model=result.model,
        provider=result.provider,
    )


@router.post("/tool-demo", response_model=ToolDemoResponse)
async def tool_demo(req: ToolDemoRequest) -> ToolDemoResponse:
    try:
        result = await get_llm_client().tool_demo(req.message)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return ToolDemoResponse(
        ok=True,
        tool_called=result.tool_called,
        tool_name=result.tool_name,
        tool_input=result.tool_input,
        tool_result=result.tool_result,
        final_text=result.final_text,
        model=result.model,
        provider=result.provider,
    )
