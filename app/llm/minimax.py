from __future__ import annotations

from typing import Any

from anthropic import AsyncAnthropic

from app.llm.base import LLMTextResult, LLMToolResult


WEATHER_TOOL = {
    "name": "get_weather",
    "description": "Get weather of a location. The user should supply a location first.",
    "input_schema": {
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "The city and state, e.g. Hangzhou, China",
            }
        },
        "required": ["location"],
    },
}


class MiniMaxClient:
    provider = "minimax"

    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for production LLM tests")
        self.model = model
        self._client = AsyncAnthropic(api_key=api_key, base_url=base_url)

    async def chat(self, message: str) -> LLMTextResult:
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": message}],
        )
        text = _extract_text(response)
        if not text:
            raise RuntimeError("MiniMax returned an empty text response")
        return LLMTextResult(text=text, model=self.model, provider=self.provider)

    async def tool_demo(self, message: str) -> LLMToolResult:
        messages: list[dict[str, Any]] = [{"role": "user", "content": message}]
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=(
                "You must call the get_weather tool exactly once before answering. "
                "After receiving the tool result, answer briefly in the user's language."
            ),
            messages=messages,
            tools=[WEATHER_TOOL],
        )

        tool_uses = _extract_tool_uses(response)
        if not tool_uses:
            raise RuntimeError("MiniMax did not call get_weather in tool-demo")

        tool_use = tool_uses[0]
        tool_name = str(tool_use["name"])
        tool_input = tool_use["input"]
        location = str(tool_input.get("location") or "Hangzhou, China")
        tool_result = f"{location}: 24℃, sunny"

        messages.append({"role": "assistant", "content": response.content})
        messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use["id"],
                        "content": tool_result,
                    }
                ],
            }
        )

        final_response = await self._client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=messages,
            tools=[WEATHER_TOOL],
        )
        final_text = _extract_text(final_response)
        if not final_text:
            raise RuntimeError("MiniMax returned an empty final text after tool use")

        return LLMToolResult(
            tool_called=True,
            tool_name=tool_name,
            tool_input=tool_input,
            tool_result=tool_result,
            final_text=final_text,
            model=self.model,
            provider=self.provider,
        )


def _extract_text(response: Any) -> str:
    texts: list[str] = []
    for block in getattr(response, "content", []) or []:
        block_type = _get_block_value(block, "type")
        if block_type == "text":
            text = _get_block_value(block, "text")
            if text:
                texts.append(str(text))
    return "\n".join(texts).strip()


def _extract_tool_uses(response: Any) -> list[dict[str, Any]]:
    tool_uses: list[dict[str, Any]] = []
    for block in getattr(response, "content", []) or []:
        block_type = _get_block_value(block, "type")
        if block_type == "tool_use":
            tool_uses.append(
                {
                    "id": str(_get_block_value(block, "id")),
                    "name": str(_get_block_value(block, "name")),
                    "input": _get_block_value(block, "input") or {},
                }
            )
    return tool_uses


def _get_block_value(block: Any, key: str) -> Any:
    if isinstance(block, dict):
        return block.get(key)
    return getattr(block, key, None)
