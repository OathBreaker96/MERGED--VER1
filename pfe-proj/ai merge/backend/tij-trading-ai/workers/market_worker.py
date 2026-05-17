"""Background worker: refreshes market data snapshots into Redis every 2 minutes.

Fetches price + OHLCV data for:
  1. A default set of high-interest symbols (always on)
  2. Every symbol currently in any user's watchlist (dynamically read from DB)
Computed indicators are appended to each snapshot before caching.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from cache.redis_client import set_bulk_snapshots
from db.database import get_all_watched_symbols
from pipeline.market_data import (
    ASSET_CLASS_MAP,
    fetch_ohlcv,
    fetch_snapshot,
    resolve_symbol,
)
from pipeline.indicators import compute_indicators

log = logging.getLogger(__name__)

# Default always-on symbols (covers all 11 asset classes)
DEFAULT_SYMBOLS: list[str] = [
    # Stocks
    "AAPL", "TSLA", "NVDA", "MSFT", "AMZN",
    # Crypto
    "BTC", "ETH", "SOL", "BNB", "XRP",
    # Forex
    "EURUSD=X", "GBPUSD=X", "USDJPY=X",
    # Commodities
    "GC=F", "CL=F", "SI=F",
    # Indices
    "^GSPC", "^IXIC", "^DJI",
    # ETFs
    "SPY", "QQQ",
    # Bonds
    "^TNX",
    # Futures
    "ES=F",
]


async def _refresh_symbol(symbol: str) -> dict[str, Any] | None:
    """Fetch snapshot + OHLCV + indicators for one symbol. Returns enriched dict."""
    try:
        sym = resolve_symbol(symbol)
        snap = await asyncio.to_thread(fetch_snapshot, sym)
        if snap is None:
            return None
        df = await asyncio.to_thread(fetch_ohlcv, sym, "15m", 100)
        if df is not None and not df.empty:
            indicators = compute_indicators(df)
            snap["indicators"] = indicators
        else:
            snap["indicators"] = {}
        return snap
    except Exception as e:
        log.debug("Refresh error for %s: %s", symbol, e)
        return None


async def run_market_refresh() -> None:
    """Fetch all symbols and push enriched snapshots to Redis."""
    # Merge default symbols + user watchlist symbols
    watched = get_all_watched_symbols()
    all_symbols = list(dict.fromkeys(DEFAULT_SYMBOLS + watched))

    log.info("Market worker: refreshing %d symbols", len(all_symbols))
    tasks = [_refresh_symbol(s) for s in all_symbols]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    snapshots: dict[str, dict] = {}
    for sym, result in zip(all_symbols, results):
        if isinstance(result, dict) and result:
            snapshots[resolve_symbol(sym)] = result

    if snapshots:
        await set_bulk_snapshots(snapshots)
        log.info("Market worker: cached %d snapshots", len(snapshots))
