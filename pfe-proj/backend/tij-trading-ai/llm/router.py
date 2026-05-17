"""LLM router with automatic fallback chain.

Priority:
  1. Gemini (free tier — already configured in the project)
  2. Groq   (free tier — requires GROQ_API_KEY env var, free sign-up)
  3. Ollama (local fallback — requires Ollama running with qwen2.5:7b pulled)

If all three fail, a graceful error message is returned instead of crashing.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from config import GEMINI_PRO_API_KEY, GROQ_API_KEY, OLLAMA_MODEL, OLLAMA_URL
from llm.gemini_client import gemini_chat
from llm.groq_client import groq_chat

log = logging.getLogger(__name__)


async def _ollama_chat(
    system: str,
    message: str,
    history: list[tuple[str, str]],
) -> str:
    """Call local Ollama API (no extra Python library needed, pure httpx)."""
    import httpx

    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for role, content in history:
        messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})

    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
            },
        )
    if r.status_code != 200:
        raise RuntimeError(f"Ollama returned {r.status_code}: {r.text[:200]}")
    data = r.json()
    text = data.get("message", {}).get("content", "")
    if not text:
        raise RuntimeError("Ollama returned empty response")
    return text.strip()


async def generate(
    system: str,
    message: str,
    history: list[tuple[str, str]] | None = None,
) -> str:
    """Generate a response using the first available LLM provider."""
    hist = history or []

    # 1 — Gemini (primary)
    if GEMINI_PRO_API_KEY:
        try:
            return await gemini_chat(system, message, hist)
        except Exception as e:
            log.warning("Gemini failed (%s) — trying Groq", e)

    # 2 — Groq (secondary)
    if GROQ_API_KEY:
        try:
            return await groq_chat(system, message, hist)
        except Exception as e:
            log.warning("Groq failed (%s) — trying Ollama", e)

    # 3 — Ollama local fallback
    try:
        return await _ollama_chat(system, message, hist)
    except Exception as e:
        log.error("All LLM providers failed. Last error: %s", e)

    return (
        "⚠️ AI service temporarily unavailable. All providers are unreachable. "
        "Please check your API keys or ensure Ollama is running locally."
    )
