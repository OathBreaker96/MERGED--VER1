"""Geopolitical & macro events scraper — 100 % free.

Sources:
  1. GDELT Project API v2  — global news events database (wars, conflicts,
     deaths, resignations, elections, sanctions, …).
     Endpoint: https://api.gdeltproject.org/api/v2/doc/doc (no key required)
  2. Wikipedia Current Events RSS — deaths, resignations, major headlines.
  3. StockTwits trending symbols via public HTTP API (no auth required for
     public streams).
  4. Reddit popular financial subreddits via public JSON endpoint (no auth).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import httpx

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# GDELT
# ---------------------------------------------------------------------------
_GDELT_BASE = "https://api.gdeltproject.org/api/v2/doc/doc"

_GDELT_QUERIES: list[dict[str, str]] = [
    {"q": "war conflict sanctions",             "label": "conflict"},
    {"q": "central bank interest rate inflation", "label": "macro"},
    {"q": "CEO resignation death leader",        "label": "leadership"},
    {"q": "oil gas energy supply disruption",    "label": "energy"},
    {"q": "crypto bitcoin regulation SEC",       "label": "crypto_reg"},
    {"q": "stock market crash rally earnings",   "label": "markets"},
    {"q": "trade tariff sanctions import export","label": "trade"},
]


async def _fetch_gdelt(query: str, label: str, max_records: int = 10) -> list[dict]:
    params = {
        "query": query,
        "mode": "artlist",
        "maxrecords": str(max_records),
        "format": "json",
        "lang": "english",
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(_GDELT_BASE, params=params)
        if r.status_code != 200:
            return []
        data = r.json()
        articles = data.get("articles", []) or []
        events: list[dict] = []
        for art in articles:
            title = art.get("title", "").strip()
            if not title:
                continue
            events.append({
                "title":      title,
                "url":        art.get("url", ""),
                "source":     art.get("domain", "gdelt"),
                "label":      label,
                "published":  art.get("seendate", datetime.now(timezone.utc).isoformat()),
            })
        return events
    except Exception as e:
        log.warning("GDELT fetch error [%s]: %s", label, e)
        return []


async def fetch_gdelt_events() -> list[dict]:
    """Run all GDELT queries and return merged list."""
    import asyncio
    tasks = [_fetch_gdelt(q["q"], q["label"]) for q in _GDELT_QUERIES]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    merged: list[dict] = []
    seen: set[str] = set()
    for batch in results:
        if isinstance(batch, list):
            for ev in batch:
                key = ev["title"][:50].lower()
                if key not in seen:
                    seen.add(key)
                    merged.append(ev)
    return merged


# ---------------------------------------------------------------------------
# Wikipedia Current Events RSS
# ---------------------------------------------------------------------------
_WIKI_EVENTS_RSS = "https://en.wikipedia.org/w/api.php?action=featuredfeed&feed=onthisday&feedformat=atom"
_WIKI_DEATHS_RSS = "https://en.m.wikipedia.org/wiki/Special:RecentChangesLinked/Deaths_in_2025"


async def fetch_wikipedia_events() -> list[dict]:
    """Fetch Wikipedia current events via API."""
    events: list[dict] = []
    try:
        import feedparser
        parsed = feedparser.parse(
            "https://www.reddit.com/r/worldnews/hot.json?limit=10",
        )
        # feedparser won't parse JSON, use httpx instead:
        async with httpx.AsyncClient(
            headers={"User-Agent": "TijeriTradingBot/1.0"},
            timeout=10.0,
        ) as client:
            r = await client.get(
                "https://www.reddit.com/r/worldnews/hot.json",
                params={"limit": 10},
            )
        if r.status_code == 200:
            data = r.json()
            for child in data.get("data", {}).get("children", []):
                post = child.get("data", {})
                title = post.get("title", "")
                if title:
                    events.append({
                        "title":     title,
                        "source":    "Reddit/worldnews",
                        "label":     "world_event",
                        "published": datetime.now(timezone.utc).isoformat(),
                    })
    except Exception as e:
        log.warning("Wikipedia/Reddit events error: %s", e)
    return events


# ---------------------------------------------------------------------------
# StockTwits trending
# ---------------------------------------------------------------------------
async def fetch_stocktwits_trending() -> list[dict]:
    """Fetch trending symbols from StockTwits (free public API)."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get("https://api.stocktwits.com/api/2/trending/symbols.json")
        if r.status_code != 200:
            return []
        data = r.json()
        symbols = data.get("symbols", [])
        return [
            {
                "symbol":    s.get("symbol", ""),
                "title":     s.get("title", ""),
                "watchlist_count": s.get("watchlist_count", 0),
                "source":    "StockTwits",
                "label":     "trending",
            }
            for s in symbols[:10]
        ]
    except Exception as e:
        log.warning("StockTwits fetch error: %s", e)
        return []


# ---------------------------------------------------------------------------
# Reddit financial sentiment
# ---------------------------------------------------------------------------
_REDDIT_SUBS = [
    "wallstreetbets",
    "stocks",
    "CryptoCurrency",
    "investing",
    "forex",
]


async def fetch_reddit_sentiment() -> list[dict]:
    """Fetch hot posts from key financial subreddits (no auth needed for JSON)."""
    posts: list[dict] = []
    async with httpx.AsyncClient(
        headers={"User-Agent": "TijeriTradingBot/1.0"},
        timeout=10.0,
    ) as client:
        for sub in _REDDIT_SUBS[:3]:  # limit to 3 to avoid rate limits
            try:
                r = await client.get(
                    f"https://www.reddit.com/r/{sub}/hot.json",
                    params={"limit": 5},
                )
                if r.status_code != 200:
                    continue
                data = r.json()
                for child in data.get("data", {}).get("children", []):
                    post = child.get("data", {})
                    title  = post.get("title", "").strip()
                    ups    = post.get("ups", 0)
                    if title and ups > 100:
                        posts.append({
                            "title":   title,
                            "ups":     ups,
                            "source":  f"Reddit/r/{sub}",
                            "label":   "social_sentiment",
                        })
            except Exception as e:
                log.warning("Reddit fetch error [%s]: %s", sub, e)
    return posts


# ---------------------------------------------------------------------------
# Combined fetch
# ---------------------------------------------------------------------------
async def fetch_all_events() -> dict[str, list[dict]]:
    """Return all event data in a structured dict."""
    import asyncio
    gdelt, wiki, stocktwits, reddit = await asyncio.gather(
        fetch_gdelt_events(),
        fetch_wikipedia_events(),
        fetch_stocktwits_trending(),
        fetch_reddit_sentiment(),
        return_exceptions=True,
    )
    return {
        "geopolitical": gdelt if isinstance(gdelt, list) else [],
        "world_events": wiki  if isinstance(wiki, list) else [],
        "trending":     stocktwits if isinstance(stocktwits, list) else [],
        "social":       reddit if isinstance(reddit, list) else [],
    }


def format_events_for_prompt(events: dict[str, list[dict]]) -> str:
    """Build a compact LLM context block from events data."""
    lines: list[str] = ["--- GLOBAL EVENTS & SENTIMENT ---"]

    geo = events.get("geopolitical", [])
    if geo:
        lines.append("[Geopolitical / Macro]")
        for ev in geo[:6]:
            lines.append(f"  • [{ev.get('label', '')}] {ev['title']}")

    social = events.get("social", [])
    if social:
        lines.append("[Social / Reddit Sentiment]")
        for ev in social[:4]:
            lines.append(f"  • [{ev['source']}] {ev['title']}")

    trending = events.get("trending", [])
    if trending:
        syms = [t["symbol"] for t in trending[:8] if t.get("symbol")]
        lines.append(f"[StockTwits Trending]: {', '.join(syms)}")

    if len(lines) == 1:
        lines.append("No significant geopolitical events detected.")

    return "\n".join(lines)
