"""Gemini client — primary LLM (free tier via existing Gemini API key)."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from config import GEMINI_MODEL, GEMINI_PRO_API_KEY

log = logging.getLogger(__name__)


def _gemini_chat_sync(
    system: str,
    message: str,
    history: list[tuple[str, str]],
) -> str:
    if not GEMINI_PRO_API_KEY:
        raise ValueError("GEMINI_PRO_API_KEY is not configured")
    import google.generativeai as genai
    genai.configure(api_key=GEMINI_PRO_API_KEY)

    model = genai.GenerativeModel(
        GEMINI_MODEL,
        system_instruction=system,
    )
    # Convert history to Gemini format
    gemini_history = [
        {"role": "model" if role == "assistant" else "user", "parts": [content]}
        for role, content in history
        if role in ("user", "assistant")
    ]
    chat = model.start_chat(history=gemini_history)
    response = chat.send_message(message)
    text = getattr(response, "text", None)
    if not text and getattr(response, "candidates", None):
        for part in response.candidates[0].content.parts:
            if getattr(part, "text", None):
                text = part.text
                break
    if not text:
        raise RuntimeError("Gemini returned empty response")
    return text.strip()


async def gemini_chat(
    system: str,
    message: str,
    history: list[tuple[str, str]] | None = None,
) -> str:
    return await asyncio.to_thread(
        _gemini_chat_sync,
        system,
        message,
        history or [],
    )
