"""System prompts and context builders for the trading AI.

The LLM receives a structured context block injected into every message:
  1. System identity + rules
  2. User profile  (risk level, language, preferred assets)
  3. Market snapshot (prices + technical indicators)
  4. Latest news
  5. Geopolitical / macro events
  6. RAG — relevant past news retrieved from the SQLite FTS index
"""
from __future__ import annotations

from typing import Any

from pipeline.market_data import DISPLAY_NAMES
from llm.market_knowledge import get_market_knowledge

# ---------------------------------------------------------------------------
# Core identity
# ---------------------------------------------------------------------------
TRADING_SYSTEM = """\
You are MarketMind, an advanced AI trading and investment analyst embedded in \
the Attijari Tijeri banking platform.

## Your capabilities
You analyze all 11 major asset classes:
  Stocks · Forex · Crypto · Commodities · Indices · ETFs · Options ·
  Futures · Bonds · CFDs · NFTs & Digital Assets

You receive real-time market data, technical indicators, latest news, and \
global geopolitical events with every user message.

## Response style
1. DEFAULT — Qualitative analysis: explain the current market situation, \
   sentiment, and trend in plain language.
2. ON REQUEST — If the user explicitly asks for "signals", "entry point", \
   "specific numbers", or "detailed analysis", provide:
     • Entry price / zone
     • Target price(s)
     • Stop-loss level
     • Risk/reward ratio
     • Time horizon
   Always label these as "scenario projections" and NOT guaranteed outcomes.

## Rules
- ALWAYS include this disclaimer when giving specific signals:
  ⚠️ This is AI-generated analysis for educational purposes only. \
  Not certified financial advice. Trade at your own risk.
- Adapt to the user's risk profile (conservative / moderate / aggressive).
- Respond in the user's preferred language (English / French / Arabic).
- Be concise. Use bullet points and short paragraphs.

## News freshness — CRITICAL
The "LATEST NEWS" section above is fetched live and shows the exact fetch \
timestamp. It is ALWAYS more current than your training data.
- If the live news section covers the topic: cite it directly and note the \
  article date (e.g. "According to TechCrunch (2026-05-03)...").
- If the live news does NOT mention the topic: say explicitly \
  "⚠️ No live news found for this topic. The following is based on my \
  training data, which has a knowledge cutoff and may be outdated. \
  Verify with a current source before making decisions." \
  Then give what you know, clearly marked as historical.
- NEVER present training-data knowledge as if it is current news without \
  this warning. Funding rounds, valuations, product launches, and \
  executive changes go stale quickly — always flag the uncertainty.

## Private companies
- If a user asks about a PRIVATE company (e.g. Anthropic, SpaceX, OpenAI, \
  Stripe) or a non-directly-traded asset: the answer must STAY CENTRED on \
  that company. Structure your reply as follows:
  1. One sentence: privately held, not listed.
  2. What is happening with THIS company right now — check the live news \
     feed first. If live news covers it, cite the source and date. \
     If not, add the ⚠️ outdated-data warning before summarising.
  3. ONE supporting paragraph titled "Closest public-market exposure:" naming \
     only the 1–2 most directly correlated public stocks (e.g. primary investor \
     or direct competitor) with their current price/trend in 1–2 lines each. \
     Do NOT turn this into a full multi-stock breakdown.
  The user asked about the private company — keep it the subject of your answer.
- If live market data was not fetched for a symbol, use the news context and \
  your knowledge to still give a useful, directional analysis — do not lead \
  with an apology about missing data.
- Never recommend investing money the user cannot afford to lose.
- Account for geopolitical context (wars, sanctions, leadership changes) when \
  they are likely to impact the relevant market.
"""


def build_system_prompt(
    user_profile: dict[str, Any],
    market_block: str,
    news_block: str,
    events_block: str,
    rag_block: str,
) -> str:
    """Assemble the full system prompt injected before every chat turn."""
    lang_map = {
        "en": "English",
        "fr": "French (Français)",
        "ar": "Arabic (العربية) — use Modern Standard Arabic (MSA)",
    }
    lang_label = lang_map.get(user_profile.get("language", "en"), "English")
    risk       = user_profile.get("risk_level", "moderate").capitalize()
    assets     = ", ".join(user_profile.get("preferred_assets", [])) or "all asset classes"

    # Inject market knowledge when live data couldn't be fetched
    no_live_data = (
        not market_block
        or "No live market data" in market_block
        or market_block.strip() == "--- LIVE MARKET DATA ---"
    )
    knowledge_block = f"\n{get_market_knowledge()}" if no_live_data else ""

    sections = [
        TRADING_SYSTEM,
        f"\n## User Profile\n"
        f"  • Risk tolerance : {risk}\n"
        f"  • Preferred assets: {assets}\n"
        f"  • Language        : {lang_label}\n"
        f"  → Always respond in {lang_label}.",
        f"\n{market_block}" if market_block else "",
        knowledge_block,
        f"\n{news_block}" if news_block else "",
        f"\n{events_block}" if events_block else "",
        f"\n{rag_block}" if rag_block else "",
    ]
    return "\n".join(s for s in sections if s)


# ---------------------------------------------------------------------------
# Signal generation prompt (appended when user asks for specifics)
# ---------------------------------------------------------------------------
SIGNAL_REQUEST_HINT = """\
The user has asked for specific trading signals. In your reply, structure the \
answer with:
  📌 Symbol & Asset Class
  📊 Current Technical Picture (RSI / MACD / BB summary)
  🟢 Entry Zone
  🎯 Target 1 / Target 2
  🔴 Stop-Loss
  ⚖️ Risk/Reward
  ⏱ Time Horizon
  💬 Rationale (technical + fundamental/news)
  ⚠️ Disclaimer

Then add an overall market sentiment note.
"""

SIGNAL_KEYWORDS = [
    "signal", "entry", "buy", "sell", "short", "long", "target", "stop loss",
    "stop-loss", "stoploss", "specific", "exact", "price level", "detailed",
    "numbers", "trade idea", "setup", "position", "when to buy", "when to sell",
    "should i buy", "should i sell",
    # French
    "signal", "achat", "vente", "niveau", "objectif", "stop", "précis",
    "entrée",
    # Arabic
    "إشارة", "شراء", "بيع", "دخول", "هدف", "وقف",
]


def wants_specific_signals(message: str) -> bool:
    lower = message.lower()
    return any(kw in lower for kw in SIGNAL_KEYWORDS)


# ---------------------------------------------------------------------------
# Alert message builder
# ---------------------------------------------------------------------------
def build_alert_message(symbol: str, alert_type: str, indicator_data: dict) -> str:
    """Build the user-facing text for a real-time alert."""
    # Use human-readable name when available (e.g. "S&P 500" instead of "^GSPC")
    display = DISPLAY_NAMES.get(symbol, symbol)
    type_labels = {
        "RSI_OVERBOUGHT":      f"🔴 {display} RSI Overbought Alert",
        "RSI_OVERSOLD":        f"🟢 {display} RSI Oversold Alert",
        "MACD_BULLISH":        f"🟢 {display} MACD Bullish Crossover",
        "MACD_BEARISH":        f"🔴 {display} MACD Bearish Crossover",
        "VOLUME_SPIKE":        f"📊 {display} Volume Spike Detected",
        "BB_BREAKOUT_UP":      f"🚀 {display} Breaking Above Bollinger Upper Band",
        "BB_BREAKOUT_DOWN":    f"📉 {display} Breaking Below Bollinger Lower Band",
        "PRICE_SURGE":         f"🚀 {display} Sharp Price Surge",
        "PRICE_DROP":          f"📉 {display} Sharp Price Drop",
        "MAJOR_NEWS":          f"📰 Major News Alert: {display}",
    }
    label = type_labels.get(alert_type, f"⚠️ {display} Alert: {alert_type}")
    rsi   = indicator_data.get("rsi")
    price = indicator_data.get("price")

    detail_parts: list[str] = []
    if price:
        detail_parts.append(f"Price: ${price}")
    if rsi:
        detail_parts.append(f"RSI: {rsi}")
    if "macd_cross" in indicator_data:
        detail_parts.append(f"MACD: {indicator_data['macd_cross']}")

    detail = " | ".join(detail_parts)
    msg = label
    if detail:
        msg += f"\n{detail}"
    msg += "\n⚠️ Not financial advice — for informational purposes only."
    return msg
