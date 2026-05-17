"""WebSocket endpoint for real-time trading alerts.

URL: ws://host/trading/ws/alerts?token=<JWT>

The client sends the JWT as a query parameter (standard WebSocket auth pattern
— browser WebSocket API does not support custom headers).

After connection:
  - Subscribes to Redis channels: alerts:global + alerts:user:{user_id}
  - Forwards every published message to the client as a JSON string
  - Sends a heartbeat ping every 30 s to keep the connection alive
  - Cleans up Redis subscription on disconnect
"""
from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from auth import validate_token
from cache.redis_client import get_pubsub

log = logging.getLogger(__name__)
router = APIRouter(prefix="/trading", tags=["trading-ws"])

HEARTBEAT_INTERVAL = 30  # seconds


@router.websocket("/ws/alerts")
async def websocket_alerts(
    websocket: WebSocket,
    token: str = Query(..., description="Bearer JWT token"),
) -> None:
    # Auth
    user = await validate_token(token)
    if user is None:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    user_id = user.get("id")
    await websocket.accept()
    log.info("WS connected: user_id=%s", user_id)

    pubsub = await get_pubsub()
    channels = ["alerts:global"]
    if user_id is not None:
        channels.append(f"alerts:user:{user_id}")
    await pubsub.subscribe(*channels)

    # Send a welcome message
    await websocket.send_json({
        "type": "CONNECTED",
        "message": "Connected to Attijari MarketMind real-time alerts.",
    })

    heartbeat_task = asyncio.create_task(_heartbeat(websocket))

    try:
        async for raw_msg in pubsub.listen():
            if raw_msg["type"] == "message":
                try:
                    data = json.loads(raw_msg["data"])
                    await websocket.send_json(data)
                except Exception as e:
                    log.debug("WS send error: %s", e)
    except WebSocketDisconnect:
        log.info("WS disconnected: user_id=%s", user_id)
    except Exception as e:
        log.warning("WS error for user %s: %s", user_id, e)
    finally:
        heartbeat_task.cancel()
        try:
            await pubsub.unsubscribe(*channels)
            await pubsub.aclose()
        except Exception:
            pass


async def _heartbeat(websocket: WebSocket) -> None:
    """Send periodic pings to prevent idle disconnect."""
    try:
        while True:
            await asyncio.sleep(HEARTBEAT_INTERVAL)
            await websocket.send_json({"type": "PING"})
    except Exception:
        pass
