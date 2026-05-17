"""tij-trading-ai — FastAPI application entry point.

Endpoints exposed (all under /trading/…):
  POST   /trading/chat
  GET    /trading/conversations
  GET    /trading/conversations/{id}/messages
  DELETE /trading/conversations/{id}
  GET    /trading/recommendations
  GET    /trading/profile
  PUT    /trading/profile
  GET    /trading/watchlist
  POST   /trading/watchlist
  DELETE /trading/watchlist/{symbol}
  GET    /trading/snapshot/{symbol}
  WS     /trading/ws/alerts?token=<JWT>
  GET    /trading/health
"""
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import PORT
from db.database import init_db
from routers import alert_prefs, chat, history, profile, ws
from workers.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger(__name__)

app = FastAPI(title="tij-trading-ai", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(chat.router)
app.include_router(history.router)
app.include_router(profile.router)
app.include_router(alert_prefs.router)
app.include_router(ws.router)


@app.on_event("startup")
async def startup() -> None:
    log.info("Starting tij-trading-ai…")
    # Init SQLite schema
    init_db()
    log.info("Database initialized")
    # Start background workers
    start_scheduler()


@app.on_event("shutdown")
async def shutdown() -> None:
    stop_scheduler()
    from cache.redis_client import close_redis
    await close_redis()
    log.info("tij-trading-ai shut down cleanly")


@app.get("/trading/health")
async def health():
    return {"status": "ok", "service": "tij-trading-ai"}


def run() -> None:
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=False)


if __name__ == "__main__":
    run()
