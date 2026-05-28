from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.schemas.amap import AmapPoiItem, AmapPoiSearchResponse, AmapRouteResponse, AmapWeatherResponse
from app.tools.amap import AmapError, get_amap_client


router = APIRouter(prefix="/api/amap", tags=["amap"])


@router.get("/weather", response_model=AmapWeatherResponse)
async def weather(city: str = Query("330100", min_length=1)) -> AmapWeatherResponse:
    try:
        result = await get_amap_client().get_weather(city=city)
    except AmapError as exc:
        raise HTTPException(status_code=502, detail=exc.to_dict()) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return AmapWeatherResponse(ok=True, **result.__dict__)


@router.get("/search-poi", response_model=AmapPoiSearchResponse)
async def search_poi(
    keyword: str = Query(..., min_length=1),
    city: str = Query("杭州", min_length=1),
) -> AmapPoiSearchResponse:
    try:
        pois = await get_amap_client().search_poi(keyword=keyword, city=city)
    except AmapError as exc:
        raise HTTPException(status_code=502, detail=exc.to_dict()) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return AmapPoiSearchResponse(
        ok=True,
        keyword=keyword,
        city=city,
        count=len(pois),
        pois=[AmapPoiItem(**poi.__dict__) for poi in pois],
    )


@router.get("/route", response_model=AmapRouteResponse)
async def route(
    origin: str = Query(..., min_length=1),
    destination: str = Query(..., min_length=1),
) -> AmapRouteResponse:
    try:
        result = await get_amap_client().get_driving_route(origin=origin, destination=destination)
    except AmapError as exc:
        raise HTTPException(status_code=502, detail=exc.to_dict()) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return AmapRouteResponse(ok=True, **result.__dict__)
