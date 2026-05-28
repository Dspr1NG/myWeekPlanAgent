from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from app.config import load_settings


@dataclass(frozen=True)
class AmapWeather:
    province: str
    city: str
    adcode: str
    weather: str
    temperature: str
    winddirection: str
    windpower: str
    humidity: str
    reporttime: str


@dataclass(frozen=True)
class AmapPoi:
    name: str
    address: str
    location: str
    type: str
    cityname: str
    adname: str


@dataclass(frozen=True)
class AmapRoute:
    origin: str
    destination: str
    distance_meters: int | None
    duration_seconds: int | None


class AmapError(RuntimeError):
    def __init__(self, message: str, *, info: str = "", infocode: str = "") -> None:
        super().__init__(message)
        self.info = info
        self.infocode = infocode

    def to_dict(self) -> dict[str, str]:
        return {"message": str(self), "info": self.info, "infocode": self.infocode}


class AmapClient:
    def __init__(self, api_key: str, base_url: str) -> None:
        if not api_key:
            raise ValueError("AMAP_KEY is required for production AMap tests")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    async def get_weather(self, city: str = "330100") -> AmapWeather:
        data = await self._get(
            "/v3/weather/weatherInfo",
            {"city": city, "extensions": "base", "output": "JSON"},
        )
        lives = data.get("lives") or []
        if not lives:
            raise AmapError("AMap weather returned no live weather data")
        live = lives[0]
        return AmapWeather(
            province=str(live.get("province", "")),
            city=str(live.get("city", "")),
            adcode=str(live.get("adcode", "")),
            weather=str(live.get("weather", "")),
            temperature=str(live.get("temperature", "")),
            winddirection=str(live.get("winddirection", "")),
            windpower=str(live.get("windpower", "")),
            humidity=str(live.get("humidity", "")),
            reporttime=str(live.get("reporttime", "")),
        )

    async def search_poi(self, keyword: str, city: str = "杭州", offset: int = 10) -> list[AmapPoi]:
        data = await self._get(
            "/v3/place/text",
            {
                "keywords": keyword,
                "city": city,
                "offset": str(offset),
                "page": "1",
                "extensions": "base",
                "output": "JSON",
            },
        )
        pois = data.get("pois") or []
        if not pois:
            raise AmapError(f"AMap POI search returned no results for keyword: {keyword}")
        return [
            AmapPoi(
                name=str(poi.get("name", "")),
                address=_normalize_address(poi.get("address", "")),
                location=str(poi.get("location", "")),
                type=str(poi.get("type", "")),
                cityname=str(poi.get("cityname", "")),
                adname=str(poi.get("adname", "")),
            )
            for poi in pois
        ]

    async def get_driving_route(self, origin: str, destination: str) -> AmapRoute:
        data = await self._get(
            "/v5/direction/driving",
            {
                "origin": origin,
                "destination": destination,
                "show_fields": "cost",
            },
        )
        route = data.get("route") or {}
        paths = route.get("paths") or []
        if not paths:
            raise AmapError("AMap driving route returned no paths")
        path = paths[0]
        cost = path.get("cost") or {}
        return AmapRoute(
            origin=str(route.get("origin") or origin),
            destination=str(route.get("destination") or destination),
            distance_meters=_to_int(path.get("distance")),
            duration_seconds=_to_int(cost.get("duration")),
        )

    async def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        request_params = dict(params)
        request_params["key"] = self.api_key
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(f"{self.base_url}{path}", params=request_params)
            response.raise_for_status()
            data = response.json()
        _ensure_amap_success(data)
        return data


def get_amap_client() -> AmapClient:
    settings = load_settings()
    return AmapClient(api_key=settings.amap_key, base_url=settings.amap_base_url)


def _ensure_amap_success(data: dict[str, Any]) -> None:
    status = str(data.get("status", ""))
    if status == "1":
        return
    info = str(data.get("info", ""))
    infocode = str(data.get("infocode", ""))
    raise AmapError(
        f"AMap API request failed: {info or 'unknown error'}",
        info=info,
        infocode=infocode,
    )


def _normalize_address(value: Any) -> str:
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    return str(value)


def _to_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value)))
    except ValueError:
        return None
