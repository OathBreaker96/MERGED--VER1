"""User trading profile and watchlist management.

GET  /trading/profile          → read profile
PUT  /trading/profile          → update risk level, language, preferred assets
GET  /trading/watchlist        → list watched symbols
POST /trading/watchlist        → add symbol
DELETE /trading/watchlist/{symbol} → remove symbol
GET  /trading/snapshot/{symbol}    → get live snapshot for one symbol
"""
from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import get_current_user
from cache.redis_client import get_market_snapshot
from db.database import (
    add_to_watchlist,
    get_profile,
    get_watchlist,
    remove_from_watchlist,
    upsert_profile,
)
from pipeline.market_data import (
    ASSET_CLASS_MAP,
    fetch_snapshot,
    get_asset_class,
    resolve_symbol,
)

router = APIRouter(prefix="/trading", tags=["trading"])


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class ProfileUpdate(BaseModel):
    risk_level: str = "moderate"        # conservative | moderate | aggressive
    preferred_assets: list[str] = []
    language: str = "en"                # en | fr | ar


class WatchlistAdd(BaseModel):
    symbol: str
    asset_class: str = "stock"


class SymbolSnapshot(BaseModel):
    symbol: str
    name: str | None
    price: float | None
    change_pct: float | None
    asset_class: str
    indicators: dict | None = None


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
@router.get("/profile")
async def get_trading_profile(user: dict[str, Any] = Depends(get_current_user)):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    return get_profile(user_id)


@router.put("/profile")
async def update_trading_profile(
    body: ProfileUpdate,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    valid_risk = {"conservative", "moderate", "aggressive"}
    if body.risk_level not in valid_risk:
        raise HTTPException(status_code=400, detail=f"risk_level must be one of {valid_risk}")
    valid_lang = {"en", "fr", "ar"}
    if body.language not in valid_lang:
        raise HTTPException(status_code=400, detail=f"language must be one of {valid_lang}")
    upsert_profile(user_id, body.risk_level, body.preferred_assets, body.language)
    return {"ok": True, "profile": get_profile(user_id)}


# ---------------------------------------------------------------------------
# Watchlist
# ---------------------------------------------------------------------------
@router.get("/watchlist")
async def get_user_watchlist(user: dict[str, Any] = Depends(get_current_user)):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    return get_watchlist(user_id)


@router.post("/watchlist")
async def add_symbol_to_watchlist(
    body: WatchlistAdd,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    resolved = resolve_symbol(body.symbol)
    asset_class = get_asset_class(resolved) or body.asset_class
    add_to_watchlist(user_id, resolved, asset_class)
    return {"ok": True, "symbol": resolved, "asset_class": asset_class}


@router.delete("/watchlist/{symbol}")
async def remove_symbol_from_watchlist(
    symbol: str,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    removed = remove_from_watchlist(user_id, symbol)
    if not removed:
        raise HTTPException(status_code=404, detail="Symbol not in watchlist")
    return {"ok": True}


# ---------------------------------------------------------------------------
# Live snapshot for one symbol
# ---------------------------------------------------------------------------
@router.get("/snapshot/{symbol}", response_model=SymbolSnapshot)
async def get_symbol_snapshot(
    symbol: str,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")

    resolved = resolve_symbol(symbol.upper())
    snap = await get_market_snapshot(resolved)
    if snap is None:
        snap = await asyncio.to_thread(fetch_snapshot, resolved)
    if snap is None:
        raise HTTPException(status_code=404, detail=f"No data found for {symbol}")

    return SymbolSnapshot(
        symbol=resolved,
        name=snap.get("name"),
        price=snap.get("price"),
        change_pct=snap.get("change_pct"),
        asset_class=snap.get("asset_class", get_asset_class(resolved)),
        indicators=snap.get("indicators"),
    )
