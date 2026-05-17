"""Alert worker: scans market conditions and publishes real-time alerts.

Runs every 2 minutes alongside the market_worker.
Alert conditions checked:
  - RSI > 75 (overbought) or RSI < 25 (oversold)
  - MACD bullish or bearish crossover
  - Price surge or drop > 3 % in the last 5 bars
  - Volume spike > 2× 20-bar average
  - Bollinger Band breakout (price closes outside the band)

Each alert type per symbol is rate-limited by ALERT_COOLDOWN (default 4 h)
to prevent notification spam.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from cache.redis_client import get_market_snapshot, publish_alert
from db.database import (
    get_all_watched_symbols,
    get_users_watching,
    is_alert_enabled_for_user,
    record_alert_sent,
    was_alert_sent_recently,
)
from llm.prompts import build_alert_message
from pipeline.market_data import resolve_symbol
from workers.market_worker import DEFAULT_SYMBOLS as _DS

log = logging.getLogger(__name__)


def _check_conditions(snap: dict[str, Any]) -> list[str]:
    """Return a list of triggered alert type strings for a given snapshot."""
    triggered: list[str] = []
    ind = snap.get("indicators", {})
    if not ind:
        return triggered

    rsi = ind.get("rsi")
    if rsi is not None:
        if rsi > 75:
            triggered.append("RSI_OVERBOUGHT")
        elif rsi < 25:
            triggered.append("RSI_OVERSOLD")

    macd_cross = ind.get("macd_cross", "")
    if "bullish_crossover" in macd_cross:
        triggered.append("MACD_BULLISH")
    elif "bearish_crossover" in macd_cross:
        triggered.append("MACD_BEARISH")

    vol_ratio = ind.get("volume_ratio")
    if vol_ratio and vol_ratio > 2.0:
        triggered.append("VOLUME_SPIKE")

    change_5 = ind.get("change_5_bars_pct")
    if change_5 is not None:
        if change_5 > 3.0:
            triggered.append("PRICE_SURGE")
        elif change_5 < -3.0:
            triggered.append("PRICE_DROP")

    bb_pos = ind.get("bb_position", "")
    if "upper_band" in bb_pos:
        triggered.append("BB_BREAKOUT_UP")
    elif "lower_band" in bb_pos:
        triggered.append("BB_BREAKOUT_DOWN")

    return triggered


async def _process_symbol(symbol: str, snap: dict[str, Any]) -> None:
    """Check conditions and publish alerts for a single symbol."""
    triggered = _check_conditions(snap)
    if not triggered:
        return

    # Who is watching this symbol?
    watching_users = get_users_watching(symbol)

    for alert_type in triggered:
        # Rate-limit: skip if we already sent this alert recently
        if was_alert_sent_recently(symbol, alert_type):
            continue

        record_alert_sent(symbol, alert_type)

        # Build the human-readable message
        indicator_data = {**snap.get("indicators", {}), "price": snap.get("price")}
        message = build_alert_message(symbol, alert_type, indicator_data)

        alert_payload = {
            "type":    alert_type,
            "symbol":  symbol,
            "message": message,
            "price":   snap.get("price"),
            "change_pct": snap.get("change_pct"),
        }

        log.info("Alert triggered: %s on %s", alert_type, symbol)

        # Publish to personal channels (skip if user disabled this symbol)
        for user_id in watching_users:
            if is_alert_enabled_for_user(user_id, symbol):
                await publish_alert(alert_payload, user_id=user_id)

        # Also publish to global channel if it's a major event
        if alert_type in ("RSI_OVERBOUGHT", "RSI_OVERSOLD", "MACD_BULLISH", "MACD_BEARISH"):
            await publish_alert(alert_payload, user_id=None)


async def run_alert_scan() -> None:
    """Scan all watched + default symbols and publish relevant alerts."""
    watched = get_all_watched_symbols()
    all_symbols = list(dict.fromkeys(_DS + watched))

    log.info("Alert worker: scanning %d symbols", len(all_symbols))

    tasks = []
    for sym in all_symbols:
        resolved = resolve_symbol(sym)
        snap = await get_market_snapshot(resolved)
        if snap:
            tasks.append(_process_symbol(resolved, snap))

    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
