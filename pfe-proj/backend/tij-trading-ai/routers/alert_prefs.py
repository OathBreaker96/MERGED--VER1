"""Alert preference management.

GET    /trading/alert-preferences          → list user's preferences
POST   /trading/alert-preferences          → enable/disable a symbol
DELETE /trading/alert-preferences/{symbol} → remove preference (reset to default)
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import get_current_user
from db.database import (
    delete_alert_preference,
    get_alert_preferences,
    set_alert_preference,
)

router = APIRouter(prefix="/trading", tags=["trading"])


class AlertPrefBody(BaseModel):
    symbol: str
    enabled: bool = True


@router.get("/alert-preferences")
async def list_alert_preferences(user: dict[str, Any] = Depends(get_current_user)):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    return get_alert_preferences(user_id)


@router.post("/alert-preferences")
async def upsert_alert_preference(
    body: AlertPrefBody,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    set_alert_preference(user_id, body.symbol, body.enabled)
    return {"ok": True, "symbol": body.symbol.upper(), "enabled": body.enabled}


@router.delete("/alert-preferences/{symbol}")
async def remove_alert_preference(
    symbol: str,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    delete_alert_preference(user_id, symbol)
    return {"ok": True, "symbol": symbol.upper(), "note": "Reset to default (enabled)"}
