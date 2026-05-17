"""Redis client for market data caching and real-time alert pub/sub.

Market snapshots are cached per-symbol with a configurable TTL (default 120 s).
News summaries are cached as a single list with a longer TTL (default 300 s).
Alerts are published on two channels:
  - alerts:user:{user_id}   → personal alerts for a specific user's watchlist
  - alerts:global           → market-wide alerts visible to everyone
"""
from __future__ import annotations

import json
import logging
from typing import Any

import redis.asyncio as aioredis

from config import MARKET_DATA_TTL, NEWS_TTL, REDIS_URL

log = logging.getLogger(__name__)

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None


# ---------------------------------------------------------------------------
# Market data cache
# ---------------------------------------------------------------------------
async def set_market_snapshot(symbol: str, data: dict[str, Any], ttl: int = MARKET_DATA_TTL) -> None:
    try:
        r = await get_redis()
        await r.setex(f"market:{symbol.upper()}", ttl, json.dumps(data))
    except Exception as e:
        log.warning("Redis set market snapshot failed: %s", e)


async def get_market_snapshot(symbol: str) -> dict[str, Any] | None:
    try:
        r = await get_redis()
        val = await r.get(f"market:{symbol.upper()}")
        return json.loads(val) if val else None
    except Exception as e:
        log.warning("Redis get market snapshot failed: %s", e)
        return None


async def set_bulk_snapshots(snapshots: dict[str, dict], ttl: int = MARKET_DATA_TTL) -> None:
    """Store multiple snapshots in one pipeline call."""
    if not snapshots:
        return
    try:
        r = await get_redis()
        async with r.pipeline() as pipe:
            for symbol, data in snapshots.items():
                await pipe.setex(f"market:{symbol.upper()}", ttl, json.dumps(data))
            await pipe.execute()
    except Exception as e:
        log.warning("Redis bulk set failed: %s", e)


# ---------------------------------------------------------------------------
# News cache
# ---------------------------------------------------------------------------
async def set_news_cache(articles: list[dict], ttl: int = NEWS_TTL) -> None:
    try:
        r = await get_redis()
        await r.setex("news:latest", ttl, json.dumps(articles))
    except Exception as e:
        log.warning("Redis set news failed: %s", e)


async def get_news_cache() -> list[dict] | None:
    try:
        r = await get_redis()
        val = await r.get("news:latest")
        return json.loads(val) if val else None
    except Exception as e:
        log.warning("Redis get news failed: %s", e)
        return None


async def set_events_cache(events: dict[str, list], ttl: int = NEWS_TTL) -> None:
    try:
        r = await get_redis()
        await r.setex("events:latest", ttl, json.dumps(events))
    except Exception as e:
        log.warning("Redis set events failed: %s", e)


async def get_events_cache() -> dict[str, list] | None:
    try:
        r = await get_redis()
        val = await r.get("events:latest")
        return json.loads(val) if val else None
    except Exception as e:
        log.warning("Redis get events failed: %s", e)
        return None


# ---------------------------------------------------------------------------
# Alert pub/sub
# ---------------------------------------------------------------------------
async def publish_alert(alert: dict[str, Any], user_id: int | None = None) -> None:
    """Publish an alert to Redis channels consumed by WebSocket connections."""
    try:
        r = await get_redis()
        payload = json.dumps(alert)
        await r.publish("alerts:global", payload)
        if user_id is not None:
            await r.publish(f"alerts:user:{user_id}", payload)
    except Exception as e:
        log.warning("Redis publish alert failed: %s", e)


async def get_pubsub() -> aioredis.client.PubSub:
    r = await get_redis()
    return r.pubsub()
