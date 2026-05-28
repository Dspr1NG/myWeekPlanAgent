from __future__ import annotations

import asyncio
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import load_settings  # noqa: E402
from app.llm.factory import get_llm_client  # noqa: E402


async def main() -> int:
    settings = load_settings()
    if not settings.anthropic_api_key_configured:
        print("ERROR: ANTHROPIC_API_KEY is required but not configured.", file=sys.stderr)
        return 1

    try:
        client = get_llm_client()

        chat_result = await client.chat("请用一句话回复：MiniMax 普通对话连通性测试成功。")
        if not chat_result.text.strip():
            print("ERROR: MiniMax chat returned empty text.", file=sys.stderr)
            return 1
        print("MiniMax chat check: PASS")
        print(f"Model: {chat_result.model}")
        print(f"Text length: {len(chat_result.text.strip())}")

        tool_result = await client.tool_demo("请调用 get_weather 工具查询杭州天气，然后用一句话总结。")
        if not tool_result.tool_called:
            print("ERROR: MiniMax tool-demo did not call a tool.", file=sys.stderr)
            return 1
        if tool_result.tool_name != "get_weather":
            print(f"ERROR: Unexpected tool name: {tool_result.tool_name}", file=sys.stderr)
            return 1
        if not tool_result.final_text.strip():
            print("ERROR: MiniMax tool-demo returned empty final text.", file=sys.stderr)
            return 1
        print("MiniMax tool-demo check: PASS")
        print(f"Tool: {tool_result.tool_name}")
        print(f"Final text length: {len(tool_result.final_text.strip())}")

    except Exception as exc:
        print(f"ERROR: MiniMax production check failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
