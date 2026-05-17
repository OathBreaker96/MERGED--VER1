"""Market data fetcher covering all 11 asset classes.

Sources (100 % free, no API key required):
  - yfinance  → Stocks, ETFs, Forex, Commodities, Indices, Bonds, Futures, Options
  - ccxt      → Crypto (Binance public API, no auth)
  - pycoingecko → NFTs / Digital assets metadata + prices
"""
from __future__ import annotations

import logging
import re
from typing import Any

import pandas as pd

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Symbol routing table
# ---------------------------------------------------------------------------
ASSET_CLASS_MAP: dict[str, str] = {
    # --- Stocks ---
    "AAPL": "stock", "TSLA": "stock", "MSFT": "stock", "AMZN": "stock",
    "GOOGL": "stock", "META": "stock", "NVDA": "stock", "JPM": "stock",
    "GS": "stock", "BAC": "stock", "AMD": "stock", "INTC": "stock",
    "NFLX": "stock", "DIS": "stock", "BABA": "stock", "TSM": "stock",
    # --- ETFs ---
    "SPY": "etf", "QQQ": "etf", "GLD": "etf", "IWM": "etf",
    "VTI": "etf", "EEM": "etf", "TLT": "etf", "XLF": "etf",
    # --- Indices (yfinance prefix ^) ---
    "^GSPC": "index", "^DJI": "index", "^IXIC": "index", "^RUT": "index",
    "^FTSE": "index", "^N225": "index", "^HSI": "index", "^STOXX50E": "index",
    # --- Forex (yfinance suffix =X) ---
    "EURUSD=X": "forex", "GBPUSD=X": "forex", "USDJPY=X": "forex",
    "AUDUSD=X": "forex", "USDCAD=X": "forex", "USDCHF=X": "forex",
    "NZDUSD=X": "forex", "EURGBP=X": "forex",
    # --- Commodities (yfinance futures) ---
    "GC=F": "commodity",  # Gold
    "SI=F": "commodity",  # Silver
    "CL=F": "commodity",  # Crude Oil
    "NG=F": "commodity",  # Natural Gas
    "ZC=F": "commodity",  # Corn
    "ZW=F": "commodity",  # Wheat
    "HG=F": "commodity",  # Copper
    # --- Futures ---
    "ES=F": "futures",   # S&P500 futures
    "NQ=F": "futures",   # NASDAQ futures
    "YM=F": "futures",   # Dow futures
    "RTY=F": "futures",  # Russell futures
    # --- Bonds ---
    "^TNX": "bond",   # 10Y Treasury yield
    "^TYX": "bond",   # 30Y Treasury yield
    "^FVX": "bond",   # 5Y Treasury yield
    # --- CFDs (mapped to underlying instrument in yfinance) ---
    "UKOIL": "cfd",   # Brent mapped to BZ=F
    # --- Crypto (handled by ccxt/ccxt route) ---
    "BTC": "crypto", "ETH": "crypto", "BNB": "crypto", "SOL": "crypto",
    "XRP": "crypto", "ADA": "crypto", "DOGE": "crypto", "DOT": "crypto",
    "MATIC": "crypto", "AVAX": "crypto", "LINK": "crypto", "UNI": "crypto",
}

# ccxt symbols use SYMBOL/USDT on Binance
CRYPTO_CCXT: dict[str, str] = {
    "BTC": "BTC/USDT", "ETH": "ETH/USDT", "BNB": "BNB/USDT",
    "SOL": "SOL/USDT", "XRP": "XRP/USDT", "ADA": "ADA/USDT",
    "DOGE": "DOGE/USDT", "DOT": "DOT/USDT", "MATIC": "MATIC/USDT",
    "AVAX": "AVAX/USDT", "LINK": "LINK/USDT", "UNI": "UNI/USDT",
}

# Human-readable display names
DISPLAY_NAMES: dict[str, str] = {
    "AAPL": "Apple", "TSLA": "Tesla", "MSFT": "Microsoft", "AMZN": "Amazon",
    "GOOGL": "Alphabet", "META": "Meta", "NVDA": "NVIDIA", "JPM": "JPMorgan",
    "GS": "Goldman Sachs", "BAC": "Bank of America",
    "SPY": "S&P 500 ETF", "QQQ": "NASDAQ ETF", "GLD": "Gold ETF",
    "^GSPC": "S&P 500", "^DJI": "Dow Jones", "^IXIC": "NASDAQ Composite",
    "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD", "USDJPY=X": "USD/JPY",
    "GC=F": "Gold Futures", "SI=F": "Silver", "CL=F": "Crude Oil", "NG=F": "Natural Gas",
    "^TNX": "10Y US Treasury", "^TYX": "30Y US Treasury",
    "ES=F": "S&P 500 Futures", "NQ=F": "NASDAQ Futures",
    "BTC": "Bitcoin", "ETH": "Ethereum", "BNB": "BNB", "SOL": "Solana",
    "XRP": "XRP", "ADA": "Cardano", "DOGE": "Dogecoin",
}

# Alias mapping: user-friendly symbol → yfinance or ccxt symbol
ALIASES: dict[str, str] = {
    # Crypto full names
    "BITCOIN": "BTC", "BTCUSDT": "BTC", "BTCUSD": "BTC",
    "ETHEREUM": "ETH", "ETHUSDT": "ETH", "ETHUSD": "ETH",
    "SOLANA": "SOL", "CARDANO": "ADA", "DOGECOIN": "DOGE",
    "RIPPLE": "XRP", "POLKADOT": "DOT", "AVALANCHE": "AVAX",
    "CHAINLINK": "LINK", "UNISWAP": "UNI", "BINANCECOIN": "BNB",
    "MATIC": "MATIC", "POLYGON": "MATIC",
    # Forex pairs
    "EURUSD": "EURUSD=X", "GBPUSD": "GBPUSD=X", "USDJPY": "USDJPY=X",
    "AUDUSD": "AUDUSD=X", "USDCAD": "USDCAD=X", "USDCHF": "USDCHF=X",
    "NZDUSD": "NZDUSD=X", "EURGBP": "EURGBP=X",
    "EURO": "EURUSD=X", "POUND": "GBPUSD=X", "YEN": "USDJPY=X",
    # Commodities
    "GOLD": "GC=F", "OIL": "CL=F", "CRUDEOIL": "CL=F", "CRUDE": "CL=F",
    "BRENT": "BZ=F", "WTI": "CL=F",
    "SILVER": "SI=F", "GAS": "NG=F", "NATURALGAS": "NG=F",
    "COPPER": "HG=F", "CORN": "ZC=F", "WHEAT": "ZW=F",
    # Indices
    "SP500": "^GSPC", "S&P500": "^GSPC", "S&P": "^GSPC", "SPX": "^GSPC",
    "NASDAQ": "^IXIC", "NASDAQ100": "^NDX",
    "DOW": "^DJI", "DOWJONES": "^DJI", "DJIA": "^DJI",
    "RUSSELL": "^RUT", "RUSSELL2000": "^RUT",
    "FTSE": "^FTSE", "FTSE100": "^FTSE",
    "NIKKEI": "^N225", "NIKKEI225": "^N225",
    "HANGSENG": "^HSI", "EUROSTOXX": "^STOXX50E",
    # Bonds / Rates
    "10YBOND": "^TNX", "10YTREASURY": "^TNX", "TREASURIES": "^TNX",
    "30YBOND": "^TYX", "5YBOND": "^FVX",
    "TREASURY": "^TNX", "TREASURY BILLS": "^TNX", "TREASURY BILL": "^TNX",
    "T-BILL": "^TNX", "TBILL": "^TNX", "T-BILLS": "^TNX", "TBILLS": "^TNX",
    "US TREASURY": "^TNX", "USTREASURY": "^TNX",
    "BOND YIELD": "^TNX", "YIELDS": "^TNX", "YIELD": "^TNX",
    "10Y": "^TNX", "10-YEAR": "^TNX", "10YEAR": "^TNX",
    "30Y": "^TYX", "30-YEAR": "^TYX", "30YEAR": "^TYX",
    "5Y": "^FVX", "5-YEAR": "^FVX", "5YEAR": "^FVX",
    "INTEREST RATE": "^TNX", "INTEREST RATES": "^TNX", "FED RATE": "^TNX",
    # Stock company names
    "TESLA": "TSLA", "APPLE": "AAPL", "MICROSOFT": "MSFT",
    "AMAZON": "AMZN", "GOOGLE": "GOOGL", "ALPHABET": "GOOGL",
    "NVIDIA": "NVDA", "META": "META", "FACEBOOK": "META",
    "JPMORGAN": "JPM", "GOLDMAN": "GS", "BANKOFAMERICA": "BAC",
    "NETFLIX": "NFLX", "DISNEY": "DIS", "ALIBABA": "BABA",
    "AMD": "AMD", "INTEL": "INTC", "SAMSUNG": "SSNLF",
    # ETFs
    "SPY": "SPY", "QQQ": "QQQ", "GOLDETF": "GLD",
}


# ---------------------------------------------------------------------------
# Private company → related public instruments knowledge base
# ---------------------------------------------------------------------------
# Each entry: canonical key → description, curated public proxies, reason.
# Proxies are ordered by relevance (most direct first).
PRIVATE_COMPANIES: dict[str, dict] = {

    # ── AI / Technology ──────────────────────────────────────────────────────
    "OPENAI": {
        "description": "AI research company behind ChatGPT (private, ~$157B valuation)",
        "related_symbols": ["MSFT"],
        "sector_etf": "QQQ",
        "reason": "Microsoft holds ~27% and is OpenAI's exclusive Azure cloud partner.",
    },
    "ANTHROPIC": {
        "description": "AI safety & research company (private, ~$18B valuation)",
        "related_symbols": ["AMZN", "GOOGL"],
        "sector_etf": "QQQ",
        "reason": "Amazon committed $8B (primary cloud partner) and Google holds ~14%.",
    },
    "SPACEX": {
        "description": (
            "Aerospace & launch services company (private; merged with xAI Feb 2026; "
            "confidential IPO filing Apr 2026)"
        ),
        "related_symbols": ["RKLB", "GOOGL", "LMT", "NOC"],
        "sector_etf": "ITA",
        "reason": (
            "Rocket Lab (RKLB) is the closest pure-play public launch competitor; "
            "Google holds ~6% of SpaceX; Lockheed and Northrop are defense/aerospace peers."
        ),
    },
    "STARLINK": {
        "description": "SpaceX satellite internet division (private, part of SpaceX)",
        "related_symbols": ["RKLB", "GOOGL", "LMT"],
        "sector_etf": "ITA",
        "reason": "See SpaceX — Starlink is a SpaceX division, same investor/competitor set.",
    },
    "XAI": {
        "description": "Elon Musk's AI company — Grok LLM (merged into SpaceX Feb 2026)",
        "related_symbols": ["MSFT", "GOOGL", "NVDA"],
        "sector_etf": "QQQ",
        "reason": "Now part of SpaceX; MSFT (OpenAI) and GOOGL (Gemini) are direct AI competitors; NVDA supplies the compute.",
    },
    "DATABRICKS": {
        "description": "Data & AI lakehouse platform (private, ~$62B valuation)",
        "related_symbols": ["MSFT", "SNOW", "GOOGL"],
        "sector_etf": "QQQ",
        "reason": "Snowflake is the closest pure-play public competitor; Azure and GCP offer competing managed services.",
    },
    "SCALE AI": {
        "description": "AI data labeling & infrastructure platform (private)",
        "related_symbols": ["NVDA", "GOOGL"],
        "sector_etf": "QQQ",
        "reason": "NVIDIA benefits as the GPU supplier; Google is both a customer and AI-data competitor.",
    },
    "HUGGING FACE": {
        "description": "Open-source AI/ML model hub (private, ~$4.5B valuation)",
        "related_symbols": ["NVDA", "MSFT"],
        "sector_etf": "QQQ",
        "reason": "NVIDIA supplies the GPUs; Microsoft Azure is the primary cloud host for Hugging Face models.",
    },
    "PERPLEXITY AI": {
        "description": "AI-powered search engine (private)",
        "related_symbols": ["GOOGL", "MSFT"],
        "sector_etf": "QQQ",
        "reason": "Perplexity directly threatens Google Search; Microsoft (Bing/Copilot) is the other primary AI-search player.",
    },

    # ── Consumer Tech / Social ────────────────────────────────────────────────
    "BYTEDANCE": {
        "description": "Chinese tech giant behind TikTok (private)",
        "related_symbols": ["META", "GOOGL", "SNAP"],
        "sector_etf": "QQQ",
        "reason": "TikTok competes for short-video ad spend against Meta (Reels), YouTube (GOOGL), and Snap.",
    },
    "TIKTOK": {
        "description": "Short-video platform owned by ByteDance (private)",
        "related_symbols": ["META", "GOOGL", "SNAP"],
        "sector_etf": "QQQ",
        "reason": "TikTok's ad-market share comes directly at the expense of Meta, YouTube, and Snap.",
    },
    "DISCORD": {
        "description": "Gaming & community communication platform (private)",
        "related_symbols": ["MSFT", "META"],
        "sector_etf": "QQQ",
        "reason": "Microsoft attempted a $10B acquisition in 2021; Meta competes across community communication.",
    },
    "TELEGRAM": {
        "description": "Encrypted messaging platform (private)",
        "related_symbols": ["META"],
        "sector_etf": "QQQ",
        "reason": "Meta (WhatsApp, Messenger) is the dominant public messaging competitor.",
    },
    "EPIC GAMES": {
        "description": "Video game developer — Fortnite & Unreal Engine (private)",
        "related_symbols": ["SONY", "MSFT", "TTWO"],
        "sector_etf": "QQQ",
        "reason": "Sony (PlayStation) and Microsoft (Xbox) are the primary gaming ecosystem rivals; Take-Two competes in live-service games.",
    },

    # ── Design / Productivity ─────────────────────────────────────────────────
    "FIGMA": {
        "description": "Collaborative design tool (private; Adobe's $20B deal blocked by regulators)",
        "related_symbols": ["ADBE"],
        "sector_etf": "QQQ",
        "reason": "Adobe is both the blocked acquirer and the primary direct competitor.",
    },
    "CANVA": {
        "description": "Online design platform (private, ~$26B valuation)",
        "related_symbols": ["ADBE"],
        "sector_etf": "QQQ",
        "reason": "Adobe Creative Cloud is the direct competitor at the professional end of the design market.",
    },
    "NOTION": {
        "description": "All-in-one productivity & wiki tool (private)",
        "related_symbols": ["MSFT", "GOOGL"],
        "sector_etf": "QQQ",
        "reason": "Microsoft (OneNote, Teams) and Google Workspace are the dominant productivity incumbents Notion challenges.",
    },
    "GRAMMARLY": {
        "description": "AI writing assistant (private)",
        "related_symbols": ["MSFT", "GOOGL"],
        "sector_etf": "QQQ",
        "reason": "Microsoft (Copilot/Word AI) and Google (Workspace AI) are integrating directly competing writing tools.",
    },

    # ── Fintech / Payments ────────────────────────────────────────────────────
    "STRIPE": {
        "description": "Payments infrastructure company (private, ~$65B valuation)",
        "related_symbols": ["PYPL", "SQ"],
        "sector_etf": "XLF",
        "reason": "PayPal and Block (Square) are the closest public fintech competitors.",
    },
    "KLARNA": {
        "description": "Buy-now-pay-later fintech (private, pursuing IPO)",
        "related_symbols": ["PYPL", "SQ"],
        "sector_etf": "XLF",
        "reason": "PayPal and Block are the direct BNPL / checkout financing competitors.",
    },
    "REVOLUT": {
        "description": "UK-based digital banking super-app (private, ~$45B valuation)",
        "related_symbols": ["PYPL", "JPM"],
        "sector_etf": "XLF",
        "reason": "PayPal is the closest digital payments peer; JPMorgan as a traditional banking comparator.",
    },
    "CHIME": {
        "description": "US neobank / challenger bank (private, ~$25B valuation)",
        "related_symbols": ["JPM", "BAC"],
        "sector_etf": "XLF",
        "reason": "JPMorgan and Bank of America are the incumbent banks Chime disrupts.",
    },
    "BLOOMBERG LP": {
        "description": "Financial data, media & analytics company (private)",
        "related_symbols": ["ICE", "CME"],
        "sector_etf": "XLF",
        "reason": "Intercontinental Exchange (NYSE/ICE Data) and CME Group are the primary competing financial data & exchange providers.",
    },
    "BRIDGEWATER": {
        "description": "World's largest hedge fund (private, ~$150B AUM)",
        "related_symbols": ["BLK"],
        "sector_etf": "XLF",
        "reason": "BlackRock is the world's largest public asset manager — the closest benchmark for institutional investment performance.",
    },
    "VANGUARD": {
        "description": "World's second-largest asset manager (privately owned by its funds' investors)",
        "related_symbols": ["BLK"],
        "sector_etf": "XLF",
        "reason": "BlackRock is the most comparable large-cap publicly traded asset/index-fund manager.",
    },
    "FIDELITY": {
        "description": "Investment management & brokerage (private)",
        "related_symbols": ["BLK"],
        "sector_etf": "XLF",
        "reason": "BlackRock is the closest publicly traded peer in fund management and ETF products.",
    },

    # ── E-commerce / Retail ───────────────────────────────────────────────────
    "SHEIN": {
        "description": "Ultra-fast fashion e-commerce (private, pursuing IPO)",
        "related_symbols": ["AMZN", "PDD"],
        "sector_etf": "XLY",
        "reason": "Amazon and PDD (Temu parent) are the primary cross-border e-commerce competitors.",
    },
    "IKEA": {
        "description": "Global furniture & home goods retailer (private foundation structure)",
        "related_symbols": ["WMT", "TGT"],
        "sector_etf": "XLY",
        "reason": "Walmart and Target are broad retail proxies; IKEA's vertical furniture model has limited direct public comparables.",
    },
    "ALDI": {
        "description": "German discount grocery chain (private)",
        "related_symbols": ["WMT", "COST"],
        "sector_etf": "XLP",
        "reason": "Walmart and Costco are the most comparable large-scale discount and value grocery retailers.",
    },

    # ── Industrial / Consumer ─────────────────────────────────────────────────
    "CARGILL": {
        "description": "World's largest agricultural commodities trader (private)",
        "related_symbols": ["ADM", "BG"],
        "sector_etf": "QQQ",
        "reason": "Archer-Daniels-Midland and Bunge are the closest publicly traded agricultural processing & trading peers.",
    },
    "KOCH INDUSTRIES": {
        "description": "Diversified industrial & energy conglomerate (private, ~$100B revenue)",
        "related_symbols": ["XOM", "CVX"],
        "sector_etf": "XLE",
        "reason": "ExxonMobil and Chevron are the closest public peers given Koch's significant refining and energy exposure.",
    },
    "MARS": {
        "description": "Global food & confectionery company — M&M's, Snickers, Whiskas (private)",
        "related_symbols": ["HSY", "MDLZ"],
        "sector_etf": "XLP",
        "reason": "Hershey and Mondelez are the closest publicly traded confectionery/snack competitors.",
    },
    "HUAWEI": {
        "description": "Chinese telecom & consumer electronics giant (private, state-linked)",
        "related_symbols": ["AAPL", "SSNLF"],
        "sector_etf": "QQQ",
        "reason": "Apple is Huawei's primary smartphone competitor; Samsung (SSNLF) competes across mobile and networking equipment.",
    },

    # ── Professional Services ─────────────────────────────────────────────────
    "DELOITTE": {
        "description": "Big Four professional services firm (private partnership)",
        "related_symbols": ["ACN"],
        "sector_etf": "XLK",
        "reason": "Accenture is the closest publicly traded management consulting & IT services peer.",
    },
    "PWC": {
        "description": "PricewaterhouseCoopers — Big Four professional services (private partnership)",
        "related_symbols": ["ACN"],
        "sector_etf": "XLK",
        "reason": "Accenture is the primary publicly traded consulting/services peer.",
    },
    "MCKINSEY": {
        "description": "McKinsey & Company — global management consulting firm (private partnership)",
        "related_symbols": ["ACN"],
        "sector_etf": "XLK",
        "reason": "Accenture is the closest publicly traded management consulting benchmark.",
    },
}

# Aliases to detect private companies from free-text user messages.
# Sorted longest-first at lookup time so multi-word phrases match before substrings.
PRIVATE_COMPANY_ALIASES: dict[str, str] = {
    # OpenAI
    "OPENAI": "OPENAI", "OPEN AI": "OPENAI",
    "CHATGPT": "OPENAI", "GPT-4": "OPENAI", "GPT4": "OPENAI", "GPT": "OPENAI",
    # Anthropic
    "ANTHROPIC": "ANTHROPIC", "CLAUDE AI": "ANTHROPIC", "CLAUDE": "ANTHROPIC",
    # SpaceX / xAI / Starlink
    "SPACEX": "SPACEX", "SPACE X": "SPACEX",
    "STARLINK": "STARLINK",
    "XAI": "XAI", "X.AI": "XAI", "GROK": "XAI",
    # Databricks
    "DATABRICKS": "DATABRICKS",
    # Scale AI
    "SCALE AI": "SCALE AI", "SCALEAI": "SCALE AI",
    # Hugging Face
    "HUGGING FACE": "HUGGING FACE", "HUGGINGFACE": "HUGGING FACE",
    # Perplexity
    "PERPLEXITY AI": "PERPLEXITY AI", "PERPLEXITY": "PERPLEXITY AI",
    # ByteDance / TikTok
    "BYTEDANCE": "BYTEDANCE", "BYTE DANCE": "BYTEDANCE",
    "TIKTOK": "TIKTOK", "TIK TOK": "TIKTOK",
    # Discord
    "DISCORD": "DISCORD",
    # Telegram
    "TELEGRAM": "TELEGRAM",
    # Epic Games
    "EPIC GAMES": "EPIC GAMES", "EPICGAMES": "EPIC GAMES",
    "FORTNITE": "EPIC GAMES", "UNREAL ENGINE": "EPIC GAMES",
    # Design / Productivity
    "FIGMA": "FIGMA",
    "CANVA": "CANVA",
    "NOTION": "NOTION",
    "GRAMMARLY": "GRAMMARLY",
    # Fintech
    "STRIPE": "STRIPE",
    "KLARNA": "KLARNA",
    "REVOLUT": "REVOLUT",
    "CHIME": "CHIME",
    "BLOOMBERG": "BLOOMBERG LP", "BLOOMBERG LP": "BLOOMBERG LP",
    "BRIDGEWATER": "BRIDGEWATER", "BRIDGEWATER ASSOCIATES": "BRIDGEWATER",
    "RAY DALIO": "BRIDGEWATER",
    "VANGUARD": "VANGUARD",
    "FIDELITY": "FIDELITY",
    # E-commerce / Retail
    "SHEIN": "SHEIN",
    "IKEA": "IKEA",
    "ALDI": "ALDI",
    # Industrial / Consumer
    "CARGILL": "CARGILL",
    "KOCH INDUSTRIES": "KOCH INDUSTRIES", "KOCH": "KOCH INDUSTRIES",
    "MARS INC": "MARS", "MARS INCORPORATED": "MARS",
    "HUAWEI": "HUAWEI",
    # Professional services
    "DELOITTE": "DELOITTE",
    "PWC": "PWC", "PRICEWATERHOUSECOOPERS": "PWC", "PRICE WATERHOUSE": "PWC",
    "MCKINSEY": "MCKINSEY", "MCKINSEY & COMPANY": "MCKINSEY",
}


def extract_private_companies_from_text(text: str) -> list[str]:
    """Return canonical PRIVATE_COMPANIES keys detected in free-text."""
    upper = text.upper()
    found: list[str] = []
    # Sort by length descending so multi-word aliases match before substrings
    for alias in sorted(PRIVATE_COMPANY_ALIASES, key=len, reverse=True):
        if alias in upper and PRIVATE_COMPANY_ALIASES[alias] not in found:
            found.append(PRIVATE_COMPANY_ALIASES[alias])
    return found


def resolve_symbol(raw: str) -> str:
    """Normalize a user-typed symbol to a canonical key in ASSET_CLASS_MAP."""
    upper = raw.strip().upper()
    return ALIASES.get(upper, upper)


def get_asset_class(symbol: str) -> str:
    return ASSET_CLASS_MAP.get(resolve_symbol(symbol), "stock")


# ---------------------------------------------------------------------------
# yfinance fetch (stocks, etfs, forex, commodities, indices, bonds, futures)
# ---------------------------------------------------------------------------

def _fetch_yfinance(symbol: str, period: str = "2d", interval: str = "15m") -> pd.DataFrame | None:
    try:
        import yfinance as yf
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval, auto_adjust=True)
        if df.empty:
            return None
        return df
    except Exception as e:
        log.warning("yfinance fetch error for %s: %s", symbol, e)
        return None


def _yfinance_snapshot(symbol: str) -> dict[str, Any] | None:
    """Return a concise price/change snapshot for a yfinance symbol."""
    try:
        import yfinance as yf
        info = yf.Ticker(symbol).fast_info
        price   = getattr(info, "last_price", None)
        prev    = getattr(info, "previous_close", None)
        high24  = getattr(info, "day_high", None)
        low24   = getattr(info, "day_low", None)
        volume  = getattr(info, "last_volume", None)
        if price is None or price == 0:
            return None
        change_pct = ((price - prev) / prev * 100) if prev else 0.0
        return {
            "symbol": symbol,
            "price": round(float(price), 6),
            "change_pct": round(float(change_pct), 2),
            "high_24h": round(float(high24), 6) if high24 else None,
            "low_24h": round(float(low24), 6) if low24 else None,
            "volume": int(volume) if volume else None,
            "source": "yfinance",
        }
    except Exception as e:
        log.warning("yfinance snapshot error for %s: %s", symbol, e)
        return None


# ---------------------------------------------------------------------------
# Finnhub fallback (stocks, forex, crypto)
# ---------------------------------------------------------------------------
def _finnhub_snapshot(symbol: str) -> dict[str, Any] | None:
    """Fetch quote from Finnhub. Handles stocks, forex, and crypto."""
    import os, urllib.request, json as _json
    key = os.getenv("FINNHUB_API_KEY", "")
    if not key:
        return None
    # Finnhub uses different symbol formats
    fh_symbol = symbol
    asset_class = get_asset_class(symbol)
    if asset_class == "forex":
        # EURUSD=X → OANDA:EUR_USD
        base = symbol.replace("=X", "")
        if len(base) == 6:
            fh_symbol = f"OANDA:{base[:3]}_{base[3:]}"
    elif asset_class in ("commodity", "futures", "bond", "index"):
        # Finnhub doesn't support these well — skip
        return None
    try:
        url = f"https://finnhub.io/api/v1/quote?symbol={fh_symbol}&token={key}"
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = _json.loads(resp.read())
        price = data.get("c")
        prev  = data.get("pc")
        if not price or price == 0:
            return None
        change_pct = ((price - prev) / prev * 100) if prev else 0.0
        return {
            "symbol": symbol,
            "price": round(float(price), 6),
            "change_pct": round(float(change_pct), 2),
            "high_24h": round(float(data.get("h", 0)), 6) or None,
            "low_24h": round(float(data.get("l", 0)), 6) or None,
            "volume": None,
            "source": "finnhub",
        }
    except Exception as e:
        log.warning("finnhub snapshot error for %s: %s", symbol, e)
        return None


# ---------------------------------------------------------------------------
# Alpha Vantage fallback (stocks only — 25 calls/day free tier, use sparingly)
# ---------------------------------------------------------------------------
def _alpha_vantage_snapshot(symbol: str) -> dict[str, Any] | None:
    """Fetch Global Quote from Alpha Vantage. Stock symbols only."""
    import os, urllib.request, json as _json
    key = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    if not key:
        return None
    asset_class = get_asset_class(symbol)
    if asset_class not in ("stock", "etf"):
        return None
    try:
        url = (
            f"https://www.alphavantage.co/query"
            f"?function=GLOBAL_QUOTE&symbol={symbol}&apikey={key}"
        )
        with urllib.request.urlopen(url, timeout=8) as resp:
            data = _json.loads(resp.read())
        quote = data.get("Global Quote", {})
        price = float(quote.get("05. price", 0) or 0)
        if price == 0:
            return None
        change_pct = float(quote.get("10. change percent", "0").replace("%", "") or 0)
        return {
            "symbol": symbol,
            "price": round(price, 6),
            "change_pct": round(change_pct, 2),
            "high_24h": round(float(quote.get("03. high", 0) or 0), 6) or None,
            "low_24h": round(float(quote.get("04. low", 0) or 0), 6) or None,
            "volume": int(quote.get("06. volume", 0) or 0) or None,
            "source": "alpha_vantage",
        }
    except Exception as e:
        log.warning("alpha_vantage snapshot error for %s: %s", symbol, e)
        return None


# ---------------------------------------------------------------------------
# ccxt fetch (crypto via Binance public API)
# ---------------------------------------------------------------------------
def _fetch_ccxt(ccxt_symbol: str, timeframe: str = "15m", limit: int = 100) -> pd.DataFrame | None:
    try:
        import ccxt
        exchange = ccxt.binance({"enableRateLimit": True})
        ohlcv = exchange.fetch_ohlcv(ccxt_symbol, timeframe=timeframe, limit=limit)
        if not ohlcv:
            return None
        df = pd.DataFrame(ohlcv, columns=["timestamp", "Open", "High", "Low", "Close", "Volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        return df
    except Exception as e:
        log.warning("ccxt fetch error for %s: %s", ccxt_symbol, e)
        return None


def _ccxt_snapshot(ccxt_symbol: str) -> dict[str, Any] | None:
    try:
        import ccxt
        exchange = ccxt.binance({"enableRateLimit": True})
        ticker = exchange.fetch_ticker(ccxt_symbol)
        return {
            "symbol": ccxt_symbol.replace("/USDT", ""),
            "price": round(float(ticker.get("last", 0)), 6),
            "change_pct": round(float(ticker.get("percentage", 0)), 2),
            "high_24h": round(float(ticker.get("high", 0)), 6),
            "low_24h": round(float(ticker.get("low", 0)), 6),
            "volume": round(float(ticker.get("baseVolume", 0)), 2),
            "source": "ccxt/binance",
        }
    except Exception as e:
        log.warning("ccxt snapshot error for %s: %s", ccxt_symbol, e)
        return None


# ---------------------------------------------------------------------------
# CoinGecko (NFTs / digital assets)
# ---------------------------------------------------------------------------
def _coingecko_snapshot(coin_id: str) -> dict[str, Any] | None:
    """Fetch price for a CoinGecko coin id (e.g. 'bitcoin', 'ethereum')."""
    try:
        from pycoingecko import CoinGeckoAPI
        cg = CoinGeckoAPI()
        data = cg.get_price(ids=coin_id, vs_currencies="usd", include_24hr_change="true")
        if coin_id not in data:
            return None
        price     = data[coin_id].get("usd", 0)
        change    = data[coin_id].get("usd_24h_change", 0)
        return {
            "symbol": coin_id.upper(),
            "price": round(float(price), 6),
            "change_pct": round(float(change), 2),
            "source": "coingecko",
        }
    except Exception as e:
        log.warning("coingecko error for %s: %s", coin_id, e)
        return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def fetch_ohlcv(symbol: str, interval: str = "15m", bars: int = 100) -> pd.DataFrame | None:
    """Fetch OHLCV DataFrame for any supported symbol."""
    sym = resolve_symbol(symbol)
    asset_class = get_asset_class(sym)
    if asset_class == "crypto":
        ccxt_sym = CRYPTO_CCXT.get(sym)
        if ccxt_sym:
            return _fetch_ccxt(ccxt_sym, timeframe=interval, limit=bars)
        return None
    # Default: yfinance
    # Map interval to yfinance format
    iv_map = {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m",
              "1h": "1h", "4h": "4h", "1d": "1d"}
    yf_interval = iv_map.get(interval, "15m")
    # Determine period from bars
    if yf_interval in ("1m", "5m"):
        period = "1d"
    elif yf_interval in ("15m", "30m", "1h"):
        period = "5d"
    else:
        period = "60d"
    return _fetch_yfinance(sym, period=period, interval=yf_interval)


def fetch_snapshot(symbol: str) -> dict[str, Any] | None:
    """Return a quick price snapshot dict for the given symbol.

    Fallback chain: yfinance → Finnhub → Alpha Vantage (stocks/ETFs only).
    Crypto always uses ccxt/Binance which is reliable from Docker.
    """
    sym = resolve_symbol(symbol)
    asset_class = get_asset_class(sym)

    if asset_class == "crypto":
        ccxt_sym = CRYPTO_CCXT.get(sym)
        return _ccxt_snapshot(ccxt_sym) if ccxt_sym else None

    snap = _yfinance_snapshot(sym)
    if snap is None:
        log.info("yfinance failed for %s — trying Finnhub", sym)
        snap = _finnhub_snapshot(sym)
    if snap is None:
        log.info("Finnhub failed for %s — trying Alpha Vantage", sym)
        snap = _alpha_vantage_snapshot(sym)

    if snap:
        snap["name"] = DISPLAY_NAMES.get(sym, sym)
        snap["asset_class"] = asset_class
    return snap


def fetch_multi_snapshots(symbols: list[str]) -> dict[str, dict]:
    """Fetch snapshots for multiple symbols. Returns {symbol: snapshot}."""
    results: dict[str, dict] = {}
    for sym in symbols:
        data = fetch_snapshot(sym)
        if data:
            results[resolve_symbol(sym)] = data
    return results


# ---------------------------------------------------------------------------
# Symbol extraction from free text
# ---------------------------------------------------------------------------
_KNOWN_SYMBOLS = set(ASSET_CLASS_MAP.keys()) | set(ALIASES.keys())
_TICKER_RE = re.compile(r'\b([A-Z]{1,5}(?:=X|=F)?|\^[A-Z]{2,6})\b')


def extract_symbols_from_text(text: str) -> list[str]:
    """Extract recognized financial symbols from a user message."""
    found: list[str] = []
    upper = text.upper()
    # Check aliases first (multi-word names like 'crude oil')
    for alias in ALIASES:
        if alias in upper:
            found.append(ALIASES[alias])
    # Check ticker pattern
    for match in _TICKER_RE.finditer(upper):
        tok = match.group(1)
        resolved = resolve_symbol(tok)
        if resolved in ASSET_CLASS_MAP and resolved not in found:
            found.append(resolved)
    return list(dict.fromkeys(found))  # deduplicate preserving order
