from __future__ import annotations

from pydantic import BaseModel


class AmapWeatherResponse(BaseModel):
    ok: bool
    province: str
    city: str
    adcode: str
    weather: str
    temperature: str
    winddirection: str
    windpower: str
    humidity: str
    reporttime: str


class AmapPoiItem(BaseModel):
    name: str
    address: str
    location: str
    type: str
    cityname: str
    adname: str


class AmapPoiSearchResponse(BaseModel):
    ok: bool
    keyword: str
    city: str
    count: int
    pois: list[AmapPoiItem]


class AmapRouteResponse(BaseModel):
    ok: bool
    origin: str
    destination: str
    distance_meters: int | None
    duration_seconds: int | None
