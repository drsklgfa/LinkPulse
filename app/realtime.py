from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

from app.config import get_settings
from app.queueing import REALTIME_CHANNEL


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, workspace_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[workspace_id].add(websocket)

    async def disconnect(self, workspace_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections[workspace_id].discard(websocket)
            if not self._connections[workspace_id]:
                self._connections.pop(workspace_id, None)

    async def broadcast(self, workspace_id: str, event: dict[str, Any]) -> None:
        async with self._lock:
            sockets = list(self._connections.get(workspace_id, set()))
        stale: list[WebSocket] = []
        for websocket in sockets:
            try:
                await websocket.send_json(event)
            except Exception:
                stale.append(websocket)
        for websocket in stale:
            await self.disconnect(workspace_id, websocket)


manager = ConnectionManager()


async def redis_realtime_listener(stop_event: asyncio.Event) -> None:
    settings = get_settings()
    if not settings.redis_url:
        return
    try:
        import redis.asyncio as redis_async  # type: ignore[import-not-found]

        client = redis_async.Redis.from_url(settings.redis_url, decode_responses=True)
        pubsub = client.pubsub()
        await pubsub.subscribe(REALTIME_CHANNEL)
        while not stop_event.is_set():
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message.get("data"):
                payload = json.loads(message["data"])
                workspace_id = payload.get("workspace_id")
                if workspace_id:
                    await manager.broadcast(workspace_id, payload)
            await asyncio.sleep(0.05)
        await pubsub.unsubscribe(REALTIME_CHANNEL)
        await pubsub.close()
        await client.aclose()
    except asyncio.CancelledError:
        raise
    except Exception:
        return
