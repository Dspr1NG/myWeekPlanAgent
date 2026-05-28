from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class LLMTextResult:
    text: str
    model: str
    provider: str


@dataclass(frozen=True)
class LLMToolResult:
    tool_called: bool
    tool_name: str
    tool_input: dict[str, object] = field(default_factory=dict)
    tool_result: str = ""
    final_text: str = ""
    model: str = ""
    provider: str = ""


class LLMClient(Protocol):
    async def chat(self, message: str) -> LLMTextResult:
        """Send a plain message and return the model text."""

    async def tool_demo(self, message: str) -> LLMToolResult:
        """Run a minimal model -> tool -> model loop."""
