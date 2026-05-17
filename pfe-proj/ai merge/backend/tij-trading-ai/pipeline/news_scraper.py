"""News aggregator — 100 % free, no API key required.

Sources:
  - RSS feeds from BBC Business, Yahoo Finance, CNBC, MarketWatch, CoinDesk,
    CoinTelegraph, Al Jazeera Business, Investing.com, Reuters via alternate feeds.
  - Saves articles to the SQLite FTS5 table for RAG retrieval.
  - Caches the latest list in Redis.
"""
from __future__ import annotations

import logging
import urllib.parse
from datetime import datetime, timezone
from typing import Any

import feedparser

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Feed definitions  (url, category, tags)
# ---------------------------------------------------------------------------
FEEDS: list[dict[str, Any]] = [
    # ── General finance / stocks ──────────────────────────────────────────────
    {
        "url": "https://finance.yahoo.com/news/rssindex",
        "source": "Yahoo Finance",
        "category": "general",
    },
    {
        "url": "https://feeds.bbci.co.uk/news/business/rss.xml",
        "source": "BBC Business",
        "category": "general",
    },
    {
        "url": "https://www.cnbc.com/id/10000664/device/rss/rss.html",
        "source": "CNBC Markets",
        "category": "markets",
    },
    {
        "url": "https://feeds.marketwatch.com/marketwatch/topstories/",
        "source": "MarketWatch",
        "category": "markets",
    },
    # ── Tech / AI / startup news ──────────────────────────────────────────────
    # Covers Anthropic, OpenAI, Gemini, funding rounds, AI regulation, etc.
    {
        "url": "https://techcrunch.com/feed/",
        "source": "TechCrunch",
        "category": "tech",
    },
    {
        "url": "https://www.theverge.com/rss/index.xml",
        "source": "The Verge",
        "category": "tech",
    },
    {
        "url": "https://venturebeat.com/feed/",
        "source": "VentureBeat",
        "category": "tech",
    },
    {
        "url": "http://feeds.arstechnica.com/arstechnica/index",
        "source": "Ars Technica",
        "category": "tech",
    },
    {
        "url": "https://www.cnbc.com/id/19854910/device/rss/rss.html",
        "source": "CNBC Tech",
        "category": "tech",
    },
    {
        "url": "https://news.ycombinator.com/rss",
        "source": "Hacker News",
        "category": "tech",
    },
    # ── Reuters (business + technology) ───────────────────────────────────────
    {
        "url": "https://feeds.reuters.com/reuters/businessNews",
        "source": "Reuters Business",
        "category": "general",
    },
    {
        "url": "https://feeds.reuters.com/reuters/technologyNews",
        "source": "Reuters Tech",
        "category": "tech",
    },
    # ── Crypto ────────────────────────────────────────────────────────────────
    {
        "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
        "source": "CoinDesk",
        "category": "crypto",
    },
    {
        "url": "https://cointelegraph.com/rss",
        "source": "CoinTelegraph",
        "category": "crypto",
    },
    # ── Geopolitics / world events (impacts commodities, forex) ──────────────
    {
        "url": "https://www.aljazeera.com/xml/rss/all.xml",
        "source": "Al Jazeera",
        "category": "geopolitics",
    },
    # ── Forex / macro ─────────────────────────────────────────────────────────
    {
        "url": "https://www.forexfactory.com/ff_calendar.php?week=this&timezone=0",
        "source": "ForexFactory",
        "category": "forex",
    },
]

# Keywords mapping to asset symbols for tagging
_SYMBOL_KEYWORDS: dict[str, list[str]] = {
    # Crypto
    "BTC":      ["bitcoin", "btc"],
    "ETH":      ["ethereum", "eth"],
    "XRP":      ["ripple", "xrp"],
    "SOL":      ["solana", "sol"],
    "BNB":      ["binance", "bnb"],
    # Big tech stocks
    "AAPL":     ["apple", "aapl", "iphone", "ios", "app store", "tim cook"],
    "TSLA":     ["tesla", "tsla", "elon musk", "electric vehicle", "ev"],
    "NVDA":     ["nvidia", "nvda", "gpu", "cuda", "jensen huang"],
    "MSFT":     ["microsoft", "msft", "azure", "copilot", "openai", "chatgpt",
                 "gpt-4", "gpt-5", "bing ai", "sam altman"],
    "AMZN":     ["amazon", "amzn", "aws", "alexa", "anthropic", "claude ai",
                 "bedrock"],
    "META":     ["meta", "facebook", "fb", "instagram", "whatsapp", "llama",
                 "zuckerberg"],
    "GOOGL":    ["google", "alphabet", "googl", "deepmind", "gemini",
                 "waymo", "sundar pichai", "bard"],
    "JPM":      ["jpmorgan", "jp morgan", "jamie dimon"],
    # Commodities
    "GC=F":     ["gold"],
    "CL=F":     ["oil", "crude", "opec", "petroleum", "brent"],
    "NG=F":     ["natural gas"],
    # Indices
    "^GSPC":    ["s&p", "s&p 500", "sp500"],
    "^DJI":     ["dow jones", "dow"],
    "^IXIC":    ["nasdaq"],
    # Forex / macro
    "EURUSD=X": ["euro", "eur/usd", "eurusd", "ecb", "european central bank"],
    "GBP":      ["pound", "gbp", "sterling", "bank of england"],
    "^TNX":     ["treasury", "bond yield", "fed", "federal reserve",
                 "interest rate", "jerome powell", "fomc"],
    # AI sector (tags articles about AI to NVDA/MSFT/GOOGL as correlated proxies)
    "NVDA":     ["nvidia", "nvda", "ai chip", "artificial intelligence",
                 "large language model", "llm", "anthropic", "openai",
                 "mistral", "groq", "hugging face", "ai funding",
                 "ai regulation", "ai safety", "generative ai"],
}


def _tag_symbols(text: str) -> list[str]:
    lower = text.lower()
    found: list[str] = []
    for sym, keywords in _SYMBOL_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            found.append(sym)
    return found


def _parse_date(entry: Any) -> str:
    """Try to extract a UTC ISO date string from an RSS entry."""
    for attr in ("published_parsed", "updated_parsed"):
        t = getattr(entry, attr, None)
        if t:
            try:
                return datetime(*t[:6], tzinfo=timezone.utc).isoformat()
            except Exception:
                pass
    return datetime.now(timezone.utc).isoformat()


def _fetch_feed(feed_def: dict) -> list[dict]:
    """Fetch and parse one RSS feed. Returns list of article dicts."""
    articles: list[dict] = []
    try:
        parsed = feedparser.parse(feed_def["url"])
        for entry in (parsed.entries or [])[:20]:  # max 20 per feed
            title   = getattr(entry, "title", "").strip()
            summary = getattr(entry, "summary", getattr(entry, "description", "")).strip()
            if not title:
                continue
            # Strip basic HTML from summary
            import re
            summary = re.sub(r"<[^>]+>", " ", summary)
            summary = re.sub(r"\s+", " ", summary).strip()[:500]

            pub = _parse_date(entry)
            symbols = _tag_symbols(f"{title} {summary}")
            articles.append({
                "title":        title,
                "summary":      summary,
                "source":       feed_def["source"],
                "category":     feed_def["category"],
                "published_at": pub,
                "symbols":      symbols,
                "url":          getattr(entry, "link", ""),
            })
    except Exception as e:
        log.warning("Feed fetch error [%s]: %s", feed_def["source"], e)
    return articles


def fetch_all_news() -> list[dict]:
    """Fetch all RSS feeds and return a merged, deduplicated list sorted by date desc."""
    all_articles: list[dict] = []
    seen_titles: set[str] = set()
    for feed_def in FEEDS:
        for art in _fetch_feed(feed_def):
            key = art["title"][:60].lower()
            if key not in seen_titles:
                seen_titles.add(key)
                all_articles.append(art)
    # Sort newest first
    all_articles.sort(key=lambda a: a["published_at"], reverse=True)
    return all_articles[:100]  # keep top 100


def live_search_news(query: str, max_results: int = 8) -> list[dict]:
    """Query Google News RSS for any topic in real-time — no API key required.

    Used as a fallback when the cached feeds have no articles for a topic
    (e.g. a private company like Anthropic, SpaceX, or a niche instrument).
    """
    encoded = urllib.parse.quote(query)
    url = (
        f"https://news.google.com/rss/search"
        f"?q={encoded}&hl=en-US&gl=US&ceid=US:en"
    )
    articles: list[dict] = []
    try:
        parsed = feedparser.parse(url)
        for entry in (parsed.entries or [])[:max_results]:
            title   = getattr(entry, "title", "").strip()
            summary = getattr(entry, "summary", "").strip()
            if not title:
                continue
            import re
            summary = re.sub(r"<[^>]+>", " ", summary)
            summary = re.sub(r"\s+", " ", summary).strip()[:400]
            pub = _parse_date(entry)
            articles.append({
                "title":        title,
                "summary":      summary,
                "source":       "Google News (live)",
                "category":     "live_search",
                "published_at": pub,
                "symbols":      [],
                "url":          getattr(entry, "link", ""),
            })
    except Exception as e:
        log.warning("Google News live search failed [%s]: %s", query, e)
    return articles


def filter_and_rank_news(
    articles: list[dict],
    keywords: list[str],
    limit: int = 12,
) -> list[dict]:
    """Return articles ranked so keyword-matching ones appear first.

    Matching is case-insensitive over title + summary + source.
    Non-matching articles fill remaining slots ordered by date.
    """
    if not keywords:
        return articles[:limit]

    lower_kws = [k.lower() for k in keywords]

    def _score(art: dict) -> int:
        haystack = (
            art.get("title", "") + " " +
            art.get("summary", "") + " " +
            art.get("source", "")
        ).lower()
        return sum(1 for kw in lower_kws if kw in haystack)

    matched     = [a for a in articles if _score(a) > 0]
    non_matched = [a for a in articles if _score(a) == 0]

    # Sort matched by score desc, then date desc
    matched.sort(key=lambda a: (_score(a), a.get("published_at", "")), reverse=True)

    return (matched + non_matched)[:limit]


def format_news_for_prompt(
    articles: list[dict],
    limit: int = 10,
    keywords: list[str] | None = None,
) -> str:
    """Format top news items as a compact LLM context block.

    If `keywords` is provided, relevant articles are surfaced first.
    """
    if not articles:
        return "No recent market news available."

    ranked = filter_and_rank_news(articles, keywords or [], limit)

    fetch_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [f"--- LATEST NEWS (fetched {fetch_time}) ---"]
    for art in ranked:
        pub  = art.get("published_at", "")[:16].replace("T", " ")
        syms = ", ".join(art.get("symbols", []))
        tag  = f" [{syms}]" if syms else ""
        lines.append(f"• [{pub}] [{art['source']}]{tag} {art['title']}")
        if art.get("summary"):
            lines.append(f"  {art['summary'][:250]}")
    return "\n".join(lines)
