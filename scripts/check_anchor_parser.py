from __future__ import annotations

import asyncio
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import load_settings  # noqa: E402
from app.planning.anchor_parser import parse_anchor_graph  # noqa: E402
from app.schemas.plans import ParseAnchorRequest  # noqa: E402


SAMPLE_QUERY = (
    "周六下午想带老婆和5岁孩子在杭州玩4个小时，别离家太远，"
    "最好孩子能玩，晚饭也顺便安排一下。"
)
SAMPLE_ORIGIN = "120.155070,30.274085"
SAMPLE_CITY = "杭州"


async def main() -> int:
    settings = load_settings()
    if not settings.anthropic_api_key_configured:
        print("ERROR: ANTHROPIC_API_KEY is required but not configured.", file=sys.stderr)
        return 1

    try:
        result = await parse_anchor_graph(
            ParseAnchorRequest(
                query=SAMPLE_QUERY,
                origin_location=SAMPLE_ORIGIN,
                city=SAMPLE_CITY,
            )
        )
        graph = result.anchor_graph
        anchors = {anchor.id: anchor for anchor in graph.anchors}

        checks = [
            ("intent", graph.intent == "family_half_day_activity_with_dinner"),
            ("plan_mode", graph.plan_mode == "activity_anchored"),
            ("origin", anchors["origin"].location == SAMPLE_ORIGIN),
            ("activity", anchors["activity"].category == "family_activity"),
            ("dinner", anchors["dinner"].category == "restaurant"),
            ("dinner_near", anchors["dinner"].near == "activity"),
            ("city", graph.constraints.city == SAMPLE_CITY),
            ("adults", graph.constraints.participants.adults == 2),
            ("child_age", graph.constraints.participants.children[0].age == 5),
            ("duration", graph.constraints.time.window.duration_minutes == 240),
            ("max_one_way", graph.constraints.travel.max_one_way_minutes == 35),
            ("meal_required", graph.constraints.meal.required is True),
            ("activity_radius", graph.defaults.activity_search_radius_meters == 8000),
            ("meal_radius", graph.defaults.meal_search_radius_meters == 1500),
            ("missing_date", "specific_date" in graph.missing_fields),
            ("assumptions", bool(graph.assumptions)),
        ]
        failed = [name for name, ok in checks if not ok]
        if failed:
            print(f"ERROR: Anchor parser checks failed: {', '.join(failed)}", file=sys.stderr)
            return 1

        print("Anchor parser check: PASS")
        print(f"Model: {result.model}")
        print(f"Provider: {result.provider}")
        print(f"Anchors: {len(graph.anchors)}")
    except Exception as exc:
        print(f"ERROR: Anchor parser production check failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
