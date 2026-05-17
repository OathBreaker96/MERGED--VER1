"""Groq client — secondary LLM (free tier, sign up at groq.com).

Model: llama-3.3-70b-versatile
Free limits: 30 req/min, 6 000 req/day — more than enough for a PFE project.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from config import GROQ_API_KEY, GROQ_MODEL

log = logging.getLogger(__name__)


def _groq_chat_sync(
    system: str,
    message: str,
    history: list[tuple[str, str]],
) -> str:
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is not configured")
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)

    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for role, content in (history or []):
        messages.append({"role": role if role != "assistant" else "assistant", "content": content})
    messages.append({"role": "user", "content": message})

    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        max_tokens=2048,
        temperature=0.7,
    )
    text = completion.choices[0].message.content
    if not text:
        raise RuntimeError("Groq returned empty response")
    return text.strip()


async def groq_chat(
    system: str,
    message: str,
    history: list[tuple[str, str]] | None = None,
) -> str:
    return await asyncio.to_thread(
        _groq_chat_sync,
        system,
        message,
        history or [],
    )
