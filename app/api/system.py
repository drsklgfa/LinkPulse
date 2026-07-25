from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.cache import get_cache
from app.config import get_settings
from app.database import get_db
from app.dependencies import require_admin
from app.models import ClickEvent, Job, ShortLink, User
from app.queueing import get_queue
from app.schemas import SystemStatus


router = APIRouter(prefix="/api", tags=["System"])


@router.get("/health", response_model=SystemStatus)
def health(db: Session = Depends(get_db)) -> SystemStatus:
    settings = get_settings()
    database_status = "up"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_status = "down"
    cache = get_cache()
    queue = get_queue()
    return SystemStatus(
        status="ok" if database_status == "up" else "degraded",
        version=settings.app_version,
        environment=settings.app_env,
        database=database_status,
        cache=f"{cache.name}:{'up' if cache.ping() else 'down'}",
        queue=f"{queue.name}:{'up' if queue.ping() else 'down'}",
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ready"}


@router.get("/meta")
def meta() -> dict[str, object]:
    settings = get_settings()
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "docs": "/docs",
        "features": ["short-links", "analytics", "websockets", "campaigns", "qr-codes", "cache", "worker"],
    }


@router.get("/admin/stats")
def admin_stats(_admin=Depends(require_admin), db: Session = Depends(get_db)) -> dict[str, int]:
    return {
        "users": db.scalar(select(func.count(User.id))) or 0,
        "links": db.scalar(select(func.count(ShortLink.id))) or 0,
        "clicks": db.scalar(select(func.count(ClickEvent.id))) or 0,
        "pending_jobs": db.scalar(select(func.count(Job.id)).where(Job.status.in_(["pending", "retry", "processing"]))) or 0,
        "failed_jobs": db.scalar(select(func.count(Job.id)).where(Job.status == "failed")) or 0,
    }
