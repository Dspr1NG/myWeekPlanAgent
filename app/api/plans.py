from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.planning.anchor_parser import AnchorParserError, parse_anchor_graph
from app.schemas.plans import ParseAnchorRequest, ParseAnchorResponse


router = APIRouter(prefix="/api/plans", tags=["plans"])


@router.post("/parse-anchor", response_model=ParseAnchorResponse)
async def parse_anchor(req: ParseAnchorRequest) -> ParseAnchorResponse:
    try:
        result = await parse_anchor_graph(req)
    except AnchorParserError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return ParseAnchorResponse(
        ok=True,
        anchor_graph=result.anchor_graph,
        model=result.model,
        provider=result.provider,
    )
