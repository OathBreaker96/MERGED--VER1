"""SQLite persistence for all trading-AI specific data.

Tables:
  trading_conversations / trading_messages — per-user chat history
  trading_profiles       — risk level, preferred assets, language
  watchlists             — symbols each user tracks
  recommendations        — saved AI advice with optional signal data
  news_fts               — FTS5 virtual table used as a lightweight RAG store
  alert_history          — deduplication: prevents the same alert firing twice within ALERT_COOLDOWN
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from config import DB_PATH

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
_SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS trading_conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tc_user ON trading_conversations(user_id);

CREATE TABLE IF NOT EXISTS trading_messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES trading_conversations(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'alert')),
    content         TEXT NOT NULL,
    created_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tm_conv ON trading_messages(conversation_id);

CREATE TABLE IF NOT EXISTS trading_profiles (
    user_id           INTEGER PRIMARY KEY,
    risk_level        TEXT NOT NULL DEFAULT 'moderate'
                         CHECK(risk_level IN ('conservative', 'moderate', 'aggressive')),
    preferred_assets  TEXT NOT NULL DEFAULT '[]',
    language          TEXT NOT NULL DEFAULT 'en',
    updated_at        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS watchlists (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    symbol      TEXT    NOT NULL,
    asset_class TEXT    NOT NULL DEFAULT 'stock',
    added_at    TEXT    NOT NULL,
    UNIQUE(user_id, symbol)
);
CREATE INDEX IF NOT EXISTS idx_wl_user   ON watchlists(user_id);
CREATE INDEX IF NOT EXISTS idx_wl_symbol ON watchlists(symbol);

CREATE TABLE IF NOT EXISTS recommendations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    symbol      TEXT,
    advice_type TEXT NOT NULL DEFAULT 'qualitative',
    content     TEXT NOT NULL,
    signals     TEXT,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rec_user   ON recommendations(user_id);
CREATE INDEX IF NOT EXISTS idx_rec_symbol ON recommendations(symbol);

CREATE VIRTUAL TABLE IF NOT EXISTS news_fts USING fts5(
    title,
    summary,
    source,
    published_at,
    symbols,
    doc_id UNINDEXED
);

CREATE TABLE IF NOT EXISTS alert_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol      TEXT NOT NULL,
    alert_type  TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ah_sym_type ON alert_history(symbol, alert_type);

CREATE TABLE IF NOT EXISTS alert_preferences (
    user_id    INTEGER NOT NULL,
    symbol     TEXT    NOT NULL,
    enabled    INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (user_id, symbol)
);
CREATE INDEX IF NOT EXISTS idx_ap_user ON alert_preferences(user_id);
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_dir() -> None:
    d = os.path.dirname(DB_PATH)
    if d:
        os.makedirs(d, exist_ok=True)


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.execute("PRAGMA foreign_keys=ON")
    return con


# ---------------------------------------------------------------------------
# Init
# ---------------------------------------------------------------------------
def init_db() -> None:
    _ensure_dir()
    with _conn() as con:
        con.executescript(_SCHEMA)


# ---------------------------------------------------------------------------
# Conversations
# ---------------------------------------------------------------------------
def create_conversation(user_id: int) -> int:
    now = _utc_now()
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO trading_conversations (user_id, created_at, updated_at) VALUES (?,?,?)",
            (user_id, now, now),
        )
        return cur.lastrowid  # type: ignore[return-value]


def get_conversation(conv_id: int, user_id: int) -> tuple | None:
    with _conn() as con:
        return con.execute(
            "SELECT id FROM trading_conversations WHERE id=? AND user_id=?",
            (conv_id, user_id),
        ).fetchone()


def list_conversations(user_id: int) -> list[dict]:
    with _conn() as con:
        rows = con.execute(
            """
            SELECT c.id, c.updated_at,
                   (SELECT m.content FROM trading_messages m
                    WHERE m.conversation_id=c.id AND m.role='user'
                    ORDER BY m.id LIMIT 1)
            FROM trading_conversations c
            WHERE c.user_id=?
            ORDER BY c.updated_at DESC
            """,
            (user_id,),
        ).fetchall()
    return [
        {
            "id": r[0],
            "updated_at": r[1],
            "preview": (r[2][:80] + "...") if (r[2] and len(r[2]) > 80) else (r[2] or "New chat"),
        }
        for r in rows
    ]


def add_message(conv_id: int, role: str, content: str) -> int:
    now = _utc_now()
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO trading_messages (conversation_id, role, content, created_at) VALUES (?,?,?,?)",
            (conv_id, role, content, now),
        )
        con.execute(
            "UPDATE trading_conversations SET updated_at=? WHERE id=?",
            (now, conv_id),
        )
        return cur.lastrowid  # type: ignore[return-value]


def get_recent_messages(conv_id: int, limit: int = 15) -> list[tuple[str, str]]:
    with _conn() as con:
        rows = con.execute(
            "SELECT role, content FROM trading_messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?",
            (conv_id, limit),
        ).fetchall()
    return [(r[0], r[1]) for r in reversed(rows)]


def get_all_messages(conv_id: int) -> list[dict]:
    with _conn() as con:
        rows = con.execute(
            "SELECT id, role, content, created_at FROM trading_messages WHERE conversation_id=? ORDER BY id",
            (conv_id,),
        ).fetchall()
    return [{"id": r[0], "role": r[1], "content": r[2], "created_at": r[3]} for r in rows]


def delete_conversation(conv_id: int, user_id: int) -> bool:
    with _conn() as con:
        cur = con.execute(
            "DELETE FROM trading_conversations WHERE id=? AND user_id=?",
            (conv_id, user_id),
        )
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------
def get_profile(user_id: int) -> dict[str, Any]:
    with _conn() as con:
        row = con.execute(
            "SELECT risk_level, preferred_assets, language FROM trading_profiles WHERE user_id=?",
            (user_id,),
        ).fetchone()
    if not row:
        return {"risk_level": "moderate", "preferred_assets": [], "language": "en"}
    return {"risk_level": row[0], "preferred_assets": json.loads(row[1]), "language": row[2]}


def upsert_profile(user_id: int, risk_level: str, preferred_assets: list, language: str) -> None:
    now = _utc_now()
    with _conn() as con:
        con.execute(
            """
            INSERT INTO trading_profiles (user_id, risk_level, preferred_assets, language, updated_at)
            VALUES (?,?,?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET
                risk_level       = excluded.risk_level,
                preferred_assets = excluded.preferred_assets,
                language         = excluded.language,
                updated_at       = excluded.updated_at
            """,
            (user_id, risk_level, json.dumps(preferred_assets), language, now),
        )


# ---------------------------------------------------------------------------
# Watchlists
# ---------------------------------------------------------------------------
def get_watchlist(user_id: int) -> list[dict]:
    with _conn() as con:
        rows = con.execute(
            "SELECT symbol, asset_class, added_at FROM watchlists WHERE user_id=? ORDER BY added_at DESC",
            (user_id,),
        ).fetchall()
    return [{"symbol": r[0], "asset_class": r[1], "added_at": r[2]} for r in rows]


def add_to_watchlist(user_id: int, symbol: str, asset_class: str = "stock") -> None:
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO watchlists (user_id, symbol, asset_class, added_at) VALUES (?,?,?,?)",
            (user_id, symbol.upper(), asset_class, _utc_now()),
        )


def remove_from_watchlist(user_id: int, symbol: str) -> bool:
    with _conn() as con:
        cur = con.execute(
            "DELETE FROM watchlists WHERE user_id=? AND symbol=?",
            (user_id, symbol.upper()),
        )
        return cur.rowcount > 0


def get_all_watched_symbols() -> list[str]:
    with _conn() as con:
        rows = con.execute("SELECT DISTINCT symbol FROM watchlists").fetchall()
    return [r[0] for r in rows]


def get_users_watching(symbol: str) -> list[int]:
    with _conn() as con:
        rows = con.execute(
            "SELECT DISTINCT user_id FROM watchlists WHERE symbol=?",
            (symbol.upper(),),
        ).fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------
def save_recommendation(
    user_id: int,
    symbol: str | None,
    advice_type: str,
    content: str,
    signals: dict | None = None,
) -> int:
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO recommendations (user_id, symbol, advice_type, content, signals, created_at) VALUES (?,?,?,?,?,?)",
            (user_id, symbol, advice_type, content, json.dumps(signals) if signals else None, _utc_now()),
        )
        return cur.lastrowid  # type: ignore[return-value]


def get_recommendations(user_id: int, limit: int = 20, symbol: str | None = None) -> list[dict]:
    with _conn() as con:
        if symbol:
            rows = con.execute(
                "SELECT id, symbol, advice_type, content, signals, created_at FROM recommendations WHERE user_id=? AND symbol=? ORDER BY id DESC LIMIT ?",
                (user_id, symbol.upper(), limit),
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT id, symbol, advice_type, content, signals, created_at FROM recommendations WHERE user_id=? ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
    return [
        {
            "id": r[0],
            "symbol": r[1],
            "advice_type": r[2],
            "content": r[3],
            "signals": json.loads(r[4]) if r[4] else None,
            "created_at": r[5],
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# News archive (lightweight RAG via FTS5)
# ---------------------------------------------------------------------------
def save_news_item(title: str, summary: str, source: str, published_at: str, symbols: list[str]) -> None:
    doc_id = f"{source}|{published_at}|{title[:30]}"
    with _conn() as con:
        # Keep rolling window of 500 items
        count = con.execute("SELECT COUNT(*) FROM news_fts").fetchone()[0]
        if count > 500:
            con.execute(
                "DELETE FROM news_fts WHERE rowid IN (SELECT rowid FROM news_fts ORDER BY rowid ASC LIMIT 100)"
            )
        con.execute(
            "INSERT INTO news_fts (title, summary, source, published_at, symbols, doc_id) VALUES (?,?,?,?,?,?)",
            (title, summary, source, published_at, json.dumps(symbols), doc_id),
        )


def search_news_rag(query: str, limit: int = 5) -> list[dict]:
    """Full-text search for relevant past news — used to enrich LLM context."""
    with _conn() as con:
        try:
            rows = con.execute(
                "SELECT title, summary, source, published_at FROM news_fts WHERE news_fts MATCH ? ORDER BY rank LIMIT ?",
                (query, limit),
            ).fetchall()
        except Exception:
            rows = []
    return [{"title": r[0], "summary": r[1], "source": r[2], "published_at": r[3]} for r in rows]


# ---------------------------------------------------------------------------
# Alert deduplication
# ---------------------------------------------------------------------------
def was_alert_sent_recently(symbol: str, alert_type: str, hours: int = 4) -> bool:
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    with _conn() as con:
        row = con.execute(
            "SELECT id FROM alert_history WHERE symbol=? AND alert_type=? AND created_at > ? LIMIT 1",
            (symbol, alert_type, cutoff),
        ).fetchone()
    return row is not None


def record_alert_sent(symbol: str, alert_type: str) -> None:
    with _conn() as con:
        con.execute(
            "INSERT INTO alert_history (symbol, alert_type, created_at) VALUES (?,?,?)",
            (symbol, alert_type, _utc_now()),
        )
        # Prune records older than 7 days
        con.execute("DELETE FROM alert_history WHERE created_at < datetime('now', '-7 days')")


# ---------------------------------------------------------------------------
# Alert preferences (per-user symbol opt-in / opt-out)
# ---------------------------------------------------------------------------
def get_alert_preferences(user_id: int) -> list[dict]:
    """Return all alert preferences for a user."""
    with _conn() as con:
        rows = con.execute(
            "SELECT symbol, enabled FROM alert_preferences WHERE user_id=? ORDER BY symbol",
            (user_id,),
        ).fetchall()
    return [{"symbol": r[0], "enabled": bool(r[1])} for r in rows]


def set_alert_preference(user_id: int, symbol: str, enabled: bool) -> None:
    """Enable or disable alerts for a specific symbol for a user."""
    with _conn() as con:
        con.execute(
            """
            INSERT INTO alert_preferences (user_id, symbol, enabled)
            VALUES (?,?,?)
            ON CONFLICT(user_id, symbol) DO UPDATE SET enabled = excluded.enabled
            """,
            (user_id, symbol.upper(), 1 if enabled else 0),
        )


def delete_alert_preference(user_id: int, symbol: str) -> bool:
    """Remove a preference entry (resets to default = enabled)."""
    with _conn() as con:
        cur = con.execute(
            "DELETE FROM alert_preferences WHERE user_id=? AND symbol=?",
            (user_id, symbol.upper()),
        )
        return cur.rowcount > 0


def is_alert_enabled_for_user(user_id: int, symbol: str) -> bool:
    """Return True if the user wants alerts for this symbol.

    Default is True — alerts fire unless the user has explicitly disabled them.
    """
    with _conn() as con:
        row = con.execute(
            "SELECT enabled FROM alert_preferences WHERE user_id=? AND symbol=?",
            (user_id, symbol.upper()),
        ).fetchone()
    # No row → user never configured a preference → default enabled
    return bool(row[0]) if row is not None else True
