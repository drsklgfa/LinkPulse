from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache import get_cache
from app.config import get_settings
from app.models import ClickEvent, ShortLink, utcnow
from app.queueing import REALTIME_CHANNEL, get_queue
from app.realtime import manager


def enqueue_click(db: Session, payload: dict[str, Any]) -> str:
    return get_queue().enqueue("click.record", payload, db)


def process_click_payload(db: Session, payload: dict[str, Any]) -> dict[str, Any] | None:
    link = db.get(ShortLink, payload.get("link_id"))
    if not link or link.deleted_at:
        return None
    existing = db.scalar(
        select(ClickEvent.id).where(
            ClickEvent.link_id == link.id,
            ClickEvent.visitor_hash == payload["visitor_hash"],
        ).limit(1)
    )
    is_unique = existing is None
    occurred_raw = payload.get("occurred_at")
    occurred_at = datetime.fromisoformat(occurred_raw) if isinstance(occurred_raw, str) else utcnow()
    event = ClickEvent(
        link_id=link.id,
        workspace_id=link.workspace_id,
        visitor_hash=payload["visitor_hash"],
        ip_hash=payload["ip_hash"],
        referrer=payload.get("referrer", "Direct"),
        country=payload.get("country", "Unknown"),
        region=payload.get("region", "Unknown"),
        city=payload.get("city", "Unknown"),
        device=payload.get("device", "Desktop"),
        browser=payload.get("browser", "Other"),
        os=payload.get("os", "Other"),
        user_agent=payload.get("user_agent", "")[:2000],
        latency_ms=float(payload.get("latency_ms", 0)),
        is_unique=is_unique,
        occurred_at=occurred_at,
    )
    db.add(event)
    link.click_count += 1
    if is_unique:
        link.unique_count += 1
    db.commit()
    db.refresh(event)
    get_cache().delete(f"link:{link.slug}")
    realtime_event = {
        "type": "click.recorded",
        "workspace_id": link.workspace_id,
        "data": {
            "id": event.id,
            "link_id": link.id,
            "link_title": link.title,
            "slug": link.slug,
            "click_count": link.click_count,
            "unique_count": link.unique_count,
            "referrer": event.referrer,
            "country": event.country,
            "device": event.device,
            "browser": event.browser,
            "is_unique": event.is_unique,
            "occurred_at": event.occurred_at.isoformat(),
        },
    }
    return realtime_event


def publish_realtime(event: dict[str, Any]) -> None:
    settings = get_settings()
    if not settings.redis_url:
        return
    try:
        import redis  # type: ignore[import-not-found]

        client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1.5, socket_timeout=2)
        client.publish(REALTIME_CHANNEL, json.dumps(event, default=str))
    except Exception:
        return


async def process_click_inline(db: Session, payload: dict[str, Any]) -> dict[str, Any] | None:
    event = process_click_payload(db, payload)
    if event:
        await manager.broadcast(event["workspace_id"], event)
    return event
