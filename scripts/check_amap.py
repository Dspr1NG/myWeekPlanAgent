from __future__ import annotations

import asyncio
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import load_settings  # noqa: E402
from app.tools.amap import get_amap_client  # noqa: E402


async def main() -> int:
    settings = load_settings()
    if not settings.amap_key_configured:
        print("ERROR: AMAP_KEY is required but not configured.", file=sys.stderr)
        return 1

    try:
        client = get_amap_client()

        weather = await client.get_weather(city="330100")
        if not (weather.weather or weather.temperature):
            print("ERROR: AMap weather returned empty weather fields.", file=sys.stderr)
            return 1
        print("AMap weather check: PASS")
        print(f"Weather field length: {len(weather.weather)}")

        child_pois = await client.search_poi(keyword="儿童乐园", city="杭州")
        if not child_pois or not child_pois[0].name or not child_pois[0].location:
            print("ERROR: AMap child activity POI check returned invalid data.", file=sys.stderr)
            return 1
        print("AMap POI check (child activity): PASS")
        print(f"POI count: {len(child_pois)}")

        light_food_pois = await client.search_poi(keyword="轻食餐厅", city="杭州")
        if not light_food_pois:
            print("ERROR: AMap light food POI check returned no data.", file=sys.stderr)
            return 1
        print("AMap POI check (light food): PASS")
        print(f"POI count: {len(light_food_pois)}")

        route = await client.get_driving_route(
            origin="120.155070,30.274085",
            destination="120.130663,30.259244",
        )
        if route.distance_meters is None and route.duration_seconds is None:
            print("ERROR: AMap route returned no distance or duration.", file=sys.stderr)
            return 1
        print("AMap route check: PASS")
        print(f"Distance meters: {route.distance_meters}")
        print(f"Duration seconds: {route.duration_seconds}")

    except Exception as exc:
        print(f"ERROR: AMap production check failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
