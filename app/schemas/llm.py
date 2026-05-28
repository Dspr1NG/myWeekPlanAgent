from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    ok: bool
    text: str
    model: str
    provider: str


class ToolDemoRequest(BaseModel):
    message: str = Field(..., min_length=1)


class ToolDemoResponse(BaseModel):
    ok: bool
    tool_called: bool
    tool_name: str
    tool_input: dict[str, object]
    tool_result: str
    final_text: str
    model: str
    provider: str
