# MarketMind — tij-trading-ai

AI-powered trading and investment advisor. Provides real-time market analysis across all 11 asset classes via a chat interface, with live market data, technical indicators, current news, and real-time WebSocket alerts.

**Port:** `8001` (internal) — accessed via gateway at `/trading/`  
**LLM chain:** Gemini 2.5 Flash → Groq Llama 3.3 70B → Ollama qwen2.5:7b

---

## Key Files

```
main.py               FastAPI app, APScheduler startup, router registration
config.py             All env vars (Gemini, Groq, Ollama, Redis, ports)
auth.py               JWT validation via /auth/me
pipeline/
  market_data.py      yfinance + ccxt (Binance) + CoinGecko — 60+ symbols, all 11 asset classes
  indicators.py       RSI, MACD, Bollinger Bands, EMA, Stochastic, ATR via ta library
  news_scraper.py     16 RSS feeds + Google News live search fallback; article ranking by keyword
  events_scraper.py   GDELT (7 query types) + Reddit + StockTwits
llm/
  prompts.py          System prompt builder, signal detection, news freshness rules
  router.py           Fallback chain: Gemini → Groq → Ollama
  market_knowledge.py Static market knowledge base (used when live data unavailable)
workers/
  market_worker.py    Fetches snapshots + indicators → Redis every 2 min
  news_worker.py      Fetches RSS + events → Redis + SQLite FTS5 every 5 min
  alert_worker.py     Checks market conditions → Redis pub/sub every 2 min
routers/
  chat.py             POST /trading/chat + conversation CRUD
  ws.py               WS /trading/ws/alerts — Redis subscription, heartbeat
  profile.py          Profile + watchlist CRUD, snapshot endpoint
  history.py          GET /trading/recommendations
db/database.py        SQLite: conversations, watchlists, profiles, recommendations, FTS5 news
cache/redis_client.py Market snapshot cache + pub/sub helpers
```

---

## News Pipeline

**16 RSS feeds** scraped every 5 minutes:

| Category | Sources |
|---|---|
| Markets | Yahoo Finance, CNBC Markets, MarketWatch, BBC Business |
| Tech/AI | TechCrunch, The Verge, VentureBeat, Ars Technica, CNBC Tech, Hacker News |
| Global/Business | Reuters Business, Reuters Tech |
| Crypto | CoinDesk, CoinTelegraph |
| Geopolitics | Al Jazeera |
| Forex/Macro | ForexFactory |

**Live search fallback:** When the cached news has no relevant articles for a user query (checked by company/symbol name only — not generic words), a real-time Google News RSS search is triggered (`https://news.google.com/rss/search?q=...`) before calling the LLM. This ensures current results for private companies (Anthropic, SpaceX, OpenAI) and niche topics.

**News freshness:** Every news block includes a fetch timestamp. The LLM is instructed to cite live news by source+date, or flag training-data answers with a staleness warning.

---

## API Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | /trading/health | None | Health check |
| POST | /trading/chat | JWT | Send message, receive AI response |
| GET | /trading/conversations | JWT | List conversations |
| GET | /trading/conversations/{id}/messages | JWT | Get messages |
| DELETE | /trading/conversations/{id} | JWT | Delete conversation |
| GET | /trading/recommendations | JWT | AI recommendation history |
| GET | /trading/profile | JWT | Get trading profile |
| PUT | /trading/profile | JWT | Update risk level, language, preferences |
| GET | /trading/watchlist | JWT | Get watchlist |
| POST | /trading/watchlist | JWT | Add symbol |
| DELETE | /trading/watchlist/{symbol} | JWT | Remove symbol |
| GET | /trading/snapshot/{symbol} | JWT | Live price + indicators |
| WS | /trading/ws/alerts?token=JWT | Query param | Real-time alert stream |

---

## Environment Variables

```env
GEMINI_PRO_API_KEY=...          # Required — Google AI Studio free tier
GROQ_API_KEY=...                # Optional — groq.com free tier (Llama 3.3 70B)
FINNHUB_API_KEY=...             # Optional — finnhub.io free tier (stock/forex fallback)
ALPHA_VANTAGE_API_KEY=...       # Optional — alphavantage.co free tier (stock/ETF fallback)
REDIS_URL=redis://redis:6379
TIJ_AUTH_URL=http://auth-service:8080
PORT=8001
```

---

## Running

```bash
# Full stack
cd pfe-proj
docker compose up -d --build

# Logs
docker compose logs tij-trading-ai -f
```

On first startup, the market and news workers run immediately and take 30–60 seconds to populate the Redis cache. The service responds during this window but with reduced market context.
