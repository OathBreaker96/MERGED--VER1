"""POST /trading/chat — main trading AI chat endpoint.

Flow:
  1. Validate JWT → get user
  2. Load user profile (risk level, language, watchlist) from SQLite
  3. Extract symbols mentioned in the message
  4. Build context: market snapshots + indicators + news + events + RAG news
  5. Call LLM router (Gemini → Groq → Ollama)
  6. Persist message + reply in trading_conversations
  7. Save recommendation if advice was given
  8. Return reply
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from auth import get_current_user
from cache.redis_client import get_events_cache, get_market_snapshot, get_news_cache
from db.database import (
    add_message,
    create_conversation,
    delete_conversation,
    get_all_messages,
    get_conversation,
    get_profile,
    get_recent_messages,
    get_watchlist,
    list_conversations,
    save_recommendation,
)
from llm.prompts import (
    build_system_prompt,
    wants_specific_signals,
    SIGNAL_REQUEST_HINT,
)
from llm.router import generate
from pipeline.events_scraper import format_events_for_prompt as format_events
from pipeline.indicators import compute_indicators, format_indicators_for_prompt
from pipeline.market_data import (
    PRIVATE_COMPANIES,
    extract_private_companies_from_text,
    extract_symbols_from_text,
    fetch_ohlcv,
    fetch_snapshot,
    resolve_symbol,
)
from pipeline.news_scraper import format_news_for_prompt, live_search_news

log = logging.getLogger(__name__)
router = APIRouter(prefix="/trading", tags=["trading"])


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str
    conversation_id: int | None = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: int
    message_id: int


class ConversationItem(BaseModel):
    id: int
    updated_at: str
    preview: str


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    created_at: str


# ---------------------------------------------------------------------------
# Context builder helpers
# ---------------------------------------------------------------------------
async def _build_market_block(symbols: list[str], limit: int = 5) -> str:
    """Fetch or retrieve cached snapshots and format for LLM."""
    lines: list[str] = ["--- LIVE MARKET DATA ---"]
    processed = 0
    for sym in symbols[:limit]:
        resolved = resolve_symbol(sym)
        snap = await get_market_snapshot(resolved)
        if snap is None:
            # Cache miss — fetch live (slower but correct)
            snap = await asyncio.to_thread(fetch_snapshot, resolved)
        if snap is None:
            continue
        ind = snap.get("indicators", {})
        if not ind:
            # Try to compute on the fly
            try:
                df = await asyncio.to_thread(fetch_ohlcv, resolved, "15m", 100)
                if df is not None and not df.empty:
                    ind = compute_indicators(df)
                    snap["indicators"] = ind
            except Exception:
                pass
        lines.append(format_indicators_for_prompt(resolved, snap, ind))
        processed += 1

    if processed == 0:
        return "No live market data available for the mentioned symbols."
    return "\n".join(lines)


async def _get_news_block(
    keywords: list[str] | None = None,
    specific_terms: list[str] | None = None,
    live_query: str | None = None,
) -> str:
    articles = await get_news_cache()

    # Relevance check uses only SPECIFIC terms (company/symbol names),
    # not generic words like "stocks", "are", "how's" which match everything.
    has_relevant = False
    if articles and specific_terms:
        lower_terms = [t.lower() for t in specific_terms if len(t) > 3]
        for art in articles:
            haystack = (art.get("title", "") + " " + art.get("summary", "")).lower()
            if any(term in haystack for term in lower_terms):
                has_relevant = True
                break

    # Fallback: query Google News live when cache has nothing specific
    if not has_relevant and live_query:
        live_articles = await asyncio.to_thread(live_search_news, live_query)
        if live_articles:
            articles = live_articles + (articles or [])

    if not articles:
        return ""
    return format_news_for_prompt(articles, limit=12, keywords=keywords)


async def _get_events_block() -> str:
    events = await get_events_cache()
    if not events:
        return ""
    return format_events(events)


def _get_rag_block(query: str) -> str:
    from db.database import search_news_rag
    results = search_news_rag(query, limit=4)
    if not results:
        return ""
    lines = ["--- RELEVANT PAST CONTEXT (RAG) ---"]
    for r in results:
        pub = r.get("published_at", "")[:10]
        lines.append(f"• [{r['source']} {pub}] {r['title']}")
        if r.get("summary"):
            lines.append(f"  {r['summary'][:200]}")
    return "\n".join(lines)


def _build_private_company_block(companies: list[str]) -> tuple[str, list[str]]:
    """Build a context note for private companies and return related public symbols.

    Returns:
        (context_text, list_of_related_symbols_to_fetch)
    """
    if not companies:
        return "", []

    lines = ["--- PRIVATE / NON-LISTED COMPANIES CONTEXT ---"]
    extra_symbols: list[str] = []

    for key in companies:
        info = PRIVATE_COMPANIES.get(key)
        if not info:
            continue
        related_str = ", ".join(info["related_symbols"])
        lines.append(
            f"🔒 {key.title()} — {info['description']}\n"
            f"   Related public instruments to analyse: {related_str}\n"
            f"   Why: {info['reason']}"
        )
        # Top 3 proxies per private company (data is already curated/ranked)
        for sym in info["related_symbols"][:3]:
            if sym not in extra_symbols:
                extra_symbols.append(sym)

    return "\n".join(lines), extra_symbols


# ---------------------------------------------------------------------------
# Chat endpoints
# ---------------------------------------------------------------------------
@router.post("/chat", response_model=ChatResponse)
async def post_chat(
    body: ChatRequest,
    user: dict[str, Any] = Depends(get_current_user),
) -> ChatResponse:
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")

    # Load profile + watchlist
    profile   = get_profile(user_id)
    watchlist = [w["symbol"] for w in get_watchlist(user_id)]

    # Detect explicit symbols + private companies mentioned in the message
    msg_symbols = extract_symbols_from_text(body.message)
    private_cos = extract_private_companies_from_text(body.message)
    private_block, extra_symbols = _build_private_company_block(private_cos)

    # Merge: explicit symbols + related-public symbols for private companies + watchlist
    symbols = list(dict.fromkeys(msg_symbols + extra_symbols + watchlist))[:8]

    # Build keyword list for news relevance ranking:
    # include raw message words + detected private company names + symbols
    news_keywords = (
        body.message.lower().split()
        + [c.lower() for c in private_cos]
        + [s.lower() for s in msg_symbols]
    )

    # For the live search fallback: prefer the private company name, else use the raw message
    live_query = private_cos[0] if private_cos else (body.message if msg_symbols else None)

    # Specific terms used only for the cache-relevance check (not generic words)
    specific_terms = [c.lower() for c in private_cos] + [s.lower() for s in msg_symbols]

    # Fetch context in parallel
    market_block, news_block, events_block = await asyncio.gather(
        _build_market_block(symbols or ["^GSPC", "BTC", "EURUSD=X"]),
        _get_news_block(keywords=news_keywords, specific_terms=specific_terms, live_query=live_query),
        _get_events_block(),
    )
    rag_block = await asyncio.to_thread(_get_rag_block, body.message)

    # Prepend private-company context to the market block when applicable
    if private_block:
        market_block = private_block + "\n\n" + market_block

    # Build system prompt
    system = build_system_prompt(profile, market_block, news_block, events_block, rag_block)

    # If user is asking for specific signals, append the signal instruction
    if wants_specific_signals(body.message):
        system += f"\n\n{SIGNAL_REQUEST_HINT}"

    # Resolve / create conversation
    if body.conversation_id is not None:
        conv = get_conversation(body.conversation_id, user_id)
        if conv is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        conversation_id = body.conversation_id
    else:
        conversation_id = create_conversation(user_id)

    history = get_recent_messages(conversation_id, limit=15)

    # Generate response
    try:
        reply = await generate(system, body.message, history)
    except Exception as e:
        log.error("LLM generation error: %s", e)
        raise HTTPException(status_code=503, detail=f"AI service error: {e}")

    # Persist
    add_message(conversation_id, "user", body.message)
    msg_id = add_message(conversation_id, "assistant", reply)

    # Save recommendation if symbols were detected
    if symbols:
        advice_type = "signals" if wants_specific_signals(body.message) else "qualitative"
        save_recommendation(user_id, symbols[0] if symbols else None, advice_type, reply)

    return ChatResponse(reply=reply, conversation_id=conversation_id, message_id=msg_id)


# ---------------------------------------------------------------------------
# Conversation management
# ---------------------------------------------------------------------------
@router.get("/conversations", response_model=list[ConversationItem])
async def get_conversations(user: dict[str, Any] = Depends(get_current_user)):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    return [ConversationItem(**c) for c in list_conversations(user_id)]


@router.get("/conversations/{conv_id}/messages", response_model=list[MessageItem])
async def get_conv_messages(
    conv_id: int,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    if get_conversation(conv_id, user_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return [MessageItem(**m) for m in get_all_messages(conv_id)]


@router.delete("/conversations/{conv_id}")
async def del_conversation(
    conv_id: int,
    user: dict[str, Any] = Depends(get_current_user),
):
    user_id = user.get("id")
    if user_id is None:
        raise HTTPException(status_code=401, detail="User id missing")
    if not delete_conversation(conv_id, user_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}
