"""APScheduler setup — starts background jobs on app startup."""
from __future__ import annotations

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

log = logging.getLogger(__name__)
_scheduler: AsyncIOScheduler | None = None


async def _run_market_and_alerts() -> None:
    from workers.market_worker import run_market_refresh
    from workers.alert_worker import run_alert_scan
    await run_market_refresh()
    await run_alert_scan()


async def _run_news() -> None:
    from workers.news_worker import run_news_refresh
    await run_news_refresh()


def start_scheduler() -> None:
    global _scheduler
    _scheduler = AsyncIOScheduler()

    # Market data + alerts: every 2 minutes
    _scheduler.add_job(
        _run_market_and_alerts,
        trigger="interval",
        minutes=2,
        id="market_alerts",
        replace_existing=True,
        max_instances=1,
        misfire_grace_time=30,
    )
    # News + events: every 5 minutes
    _scheduler.add_job(
        _run_news,
        trigger="interval",
        minutes=5,
        id="news_events",
        replace_existing=True,
        max_instances=1,
        misfire_grace_time=60,
    )
    _scheduler.start()
    log.info("Scheduler started: market/alerts every 2 min, news every 5 min")

    # Trigger an immediate first run so data is available on startup
    asyncio.get_event_loop().call_soon(
        lambda: asyncio.ensure_future(_initial_load())
    )


async def _initial_load() -> None:
    """Run workers once immediately on startup so the cache is warm."""
    log.info("Initial data load on startup…")
    try:
        await _run_news()
    except Exception as e:
        log.warning("Initial news load failed: %s", e)
    try:
        await _run_market_and_alerts()
    except Exception as e:
        log.warning("Initial market load failed: %s", e)
    log.info("Initial data load complete.")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        log.info("Scheduler stopped")
