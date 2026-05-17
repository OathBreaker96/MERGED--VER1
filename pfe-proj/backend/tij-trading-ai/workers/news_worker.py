"""Background worker: refreshes news and geopolitical events every 5 minutes.

Fetches from all RSS feeds + GDELT + Reddit.
Stores results in:
  - Redis (short-lived cache for the context builder)
  - SQLite FTS5 (persistent archive for RAG retrieval)
"""
from __future__ import annotations

import logging

from cache.redis_client import set_events_cache, set_news_cache
from db.database import save_news_item
from pipeline.events_scraper import fetch_all_events
from pipeline.news_scraper import fetch_all_news

log = logging.getLogger(__name__)


async def run_news_refresh() -> None:
    """Fetch news + events, cache in Redis, persist to SQLite FTS."""
    log.info("News worker: fetching RSS feeds…")
    articles = fetch_all_news()
    if articles:
        await set_news_cache(articles)
        # Persist to FTS for RAG
        for art in articles:
            try:
                save_news_item(
                    title=art["title"],
                    summary=art.get("summary", ""),
                    source=art["source"],
                    published_at=art["published_at"],
                    symbols=art.get("symbols", []),
                )
            except Exception:
                pass
        log.info("News worker: cached %d articles", len(articles))
    else:
        log.warning("News worker: no articles fetched")

    log.info("News worker: fetching geopolitical events…")
    events = await fetch_all_events()
    if events:
        await set_events_cache(events)
        log.info("News worker: events cached (%d geopolitical)", len(events.get("geopolitical", [])))
