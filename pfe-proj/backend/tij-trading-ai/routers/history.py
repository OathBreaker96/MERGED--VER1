"""GET /trading/recommendations — recommendation history for a user."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from auth import get_current_user
from db.database import get_recommendations

router = APIRouter(prefix="/trading", tags=["trading"])


class RecommendationItem(BaseModel):
    id: int
    symbol: str | None
    advice_type: str
    content: str
    signals: dict | None
    created_at: str


@router.get("/recommendations", response_model=list[RecommendationItem])
async def get_recommendation_history(
    symbol: str | None = Query(default=None, description="Filter by symbol, e.g. AAPL"),
    limit: int = Query(default=20, ge=1, le=100),
    user: dict[str, Any] = Depends(get_current_user),
) -> list[RecommendationItem]:
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    recs = get_recommendations(user_id, limit=limit, symbol=symbol)
    return [RecommendationItem(**r) for r in recs]
