from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.llm.base import LLMClient
from app.llm.factory import get_llm_client
from app.schemas.plans import AnchorGraph, ParseAnchorRequest


class AnchorParserError(RuntimeError):
    pass


@dataclass(frozen=True)
class AnchorParseResult:
    anchor_graph: AnchorGraph
    model: str
    provider: str
    raw_text: str


async def parse_anchor_graph(
    request: ParseAnchorRequest,
    llm_client: LLMClient | None = None,
) -> AnchorParseResult:
    client = llm_client or get_llm_client()
    prompt = _build_anchor_prompt(request)
    result = await client.chat(prompt)
    data = _extract_json_object(result.text)
    try:
        graph = AnchorGraph.model_validate(data)
    except ValidationError as exc:
        raise AnchorParserError(f"Anchor Graph schema validation failed: {exc}") from exc

    _validate_request_consistency(graph, request)
    return AnchorParseResult(
        anchor_graph=graph,
        model=result.model,
        provider=result.provider,
        raw_text=result.text,
    )


def _build_anchor_prompt(request: ParseAnchorRequest) -> str:
    return f"""
你是一个本地短时活动规划 Agent 的 Anchor Graph 解析器。
你只负责把用户自然语言解析成结构化 JSON，不要推荐地点，不要调用地图，不要规划路线。

请严格只输出一个 JSON object，不要输出 Markdown，不要解释。

请求输入：
query: {request.query}
origin_location: {request.origin_location}
city: {request.city}

V1 固定规则：
- origin anchor 必须使用请求中的 origin_location。
- return anchor 默认回到 origin。
- 如果用户说带老婆和孩子，participants.adults 必须是 2。
- 如果用户说孩子 5 岁，children 必须包含一个 age=5。
- 如果用户说 4 个小时，duration_minutes 必须是 240。
- 如果用户说不要太远，travel.max_one_way_minutes 默认是 35。
- 如果用户说周六下午但没有具体日期，time.date 为 null，time.resolution 为 nearest_future_saturday，missing_fields 包含 specific_date。
- 如果用户没有具体开始时间，defaults.start_time 使用 14:00。
- 亲子活动 intent 使用 family_half_day_activity_with_dinner。
- 亲子活动 plan_mode 使用 activity_anchored。
- 活动 anchor id 必须是 activity，category 必须是 family_activity。
- 晚饭 anchor id 必须是 dinner，category 必须是 restaurant，near 必须是 activity。
- defaults.activity_search_radius_meters 必须是 8000。
- defaults.meal_search_radius_meters 必须是 1500。

输出 JSON schema 形状：
{{
  "intent": "family_half_day_activity_with_dinner",
  "plan_mode": "activity_anchored",
  "anchors": [
    {{
      "id": "origin",
      "kind": "location",
      "role": "origin",
      "source": "request.origin_location",
      "location": "{request.origin_location}",
      "required": true
    }},
    {{
      "id": "return",
      "kind": "location",
      "role": "return",
      "source": "origin",
      "same_as": "origin",
      "required": true
    }},
    {{
      "id": "activity",
      "kind": "target",
      "role": "primary",
      "category": "family_activity",
      "label": "亲子活动",
      "near": "origin",
      "required": true,
      "keywords": ["儿童乐园", "亲子", "科技馆", "博物馆", "室内游乐"]
    }},
    {{
      "id": "dinner",
      "kind": "target",
      "role": "meal",
      "category": "restaurant",
      "meal_type": "dinner",
      "near": "activity",
      "required": true,
      "keywords": ["儿童友好", "家常菜", "轻食", "简餐"]
    }}
  ],
  "constraints": {{
    "city": "{request.city}",
    "time": {{
      "raw_text": "周六下午",
      "date": null,
      "resolution": "nearest_future_saturday",
      "window": {{
        "start": null,
        "end": null,
        "duration_minutes": 240
      }}
    }},
    "participants": {{
      "adults": 2,
      "children": [
        {{"age": 5}}
      ]
    }},
    "travel": {{
      "distance_preference": "nearby",
      "max_one_way_minutes": 35,
      "return_required": true
    }},
    "activity": {{
      "child_friendly": true,
      "preferred_intensity": "medium_low"
    }},
    "meal": {{
      "required": true,
      "meal_type": "dinner",
      "child_friendly": true
    }}
  }},
  "defaults": {{
    "start_time": "14:00",
    "activity_duration_minutes": 90,
    "meal_duration_minutes": 60,
    "buffer_minutes_per_leg": 10,
    "activity_search_radius_meters": 8000,
    "meal_search_radius_meters": 1500
  }},
  "missing_fields": ["specific_date"],
  "assumptions": [
    "未提供具体日期，按最近一个未来周六处理",
    "未提供结束时间，按出发后4小时内完成处理",
    "默认返回请求中的 origin_location"
  ]
}}
""".strip()


def _extract_json_object(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if not stripped:
        raise AnchorParserError("MiniMax returned empty Anchor Graph text")

    candidates = [stripped]
    if "```" in stripped:
        candidates.extend(_extract_fenced_blocks(stripped))

    decoder = json.JSONDecoder()
    for candidate in candidates:
        candidate = candidate.strip()
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            value = None
        if isinstance(value, dict):
            return value

    for start in [index for index, char in enumerate(stripped) if char == "{"]:
        try:
            value, _ = decoder.raw_decode(stripped[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value

    raise AnchorParserError("MiniMax did not return a parseable JSON object")


def _extract_fenced_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    parts = text.split("```")
    for index in range(1, len(parts), 2):
        block = parts[index].strip()
        if block.startswith("json"):
            block = block[4:].strip()
        blocks.append(block)
    return blocks


def _validate_request_consistency(graph: AnchorGraph, request: ParseAnchorRequest) -> None:
    anchors_by_id = {anchor.id: anchor for anchor in graph.anchors}
    origin = anchors_by_id["origin"]
    if origin.location != request.origin_location:
        raise AnchorParserError("Anchor Graph origin.location does not match request origin_location")
    if graph.constraints.city != request.city:
        raise AnchorParserError("Anchor Graph constraints.city does not match request city")
