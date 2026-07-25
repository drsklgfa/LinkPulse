from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Job, utcnow


QUEUE_KEY = "linkpulse:jobs"
REALTIME_CHANNEL = "linkpulse:realtime"


class QueueBackend(Protocol):
    name: str

    def enqueue(self, job_type: str, payload: dict[str, Any], db: Session | None = None) -> str: ...
    def ping(self) -> bool: ...


class DatabaseQueue:
    name = "database"

    def enqueue(self, job_type: str, payload: dict[str, Any], db: Session | None = None) -> str:
        if db is None:
            from app.database import SessionLocal

            with SessionLocal() as own_db:
                job = Job(type=job_type, payload=payload)
                own_db.add(job)
                own_db.commit()
                own_db.refresh(job)
                return job.id
        job = Job(type=job_type, payload=payload)
        db.add(job)
        db.commit()
        db.refresh(job)
        return job.id

    def ping(self) -> bool:
        return True


class RedisQueue:
    name = "redis"

    def __init__(self, url: str) -> None:
        import redis  # type: ignore[import-not-found]

        self.client = redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=1.5, socket_timeout=3)

    def enqueue(self, job_type: str, payload: dict[str, Any], db: Session | None = None) -> str:
        import uuid

        job_id = str(uuid.uuid4())
        envelope = {"id": job_id, "type": job_type, "payload": payload, "enqueued_at": utcnow().isoformat()}
        self.client.lpush(QUEUE_KEY, json.dumps(envelope, default=str))
        return job_id

    def ping(self) -> bool:
        return bool(self.client.ping())


_db_queue = DatabaseQueue()
_queue_backend: QueueBackend | None = None


def get_queue() -> QueueBackend:
    global _queue_backend
    if _queue_backend is not None:
        return _queue_backend
    settings = get_settings()
    if settings.redis_url:
        try:
            backend = RedisQueue(settings.redis_url)
            backend.ping()
            _queue_backend = backend
            return backend
        except Exception:
            pass
    _queue_backend = _db_queue
    return _queue_backend


def claim_database_job(db: Session) -> Job | None:
    now = utcnow()
    stale_before = now - timedelta(minutes=10)
    job = db.scalar(
        select(Job)
        .where(
            Job.status.in_(["pending", "retry"]),
            Job.available_at <= now,
            (Job.locked_at.is_(None) | (Job.locked_at < stale_before)),
        )
        .order_by(Job.created_at.asc())
        .limit(1)
    )
    if not job:
        return None
    job.status = "processing"
    job.locked_at = now
    job.attempts += 1
    db.commit()
    db.refresh(job)
    return job


def complete_database_job(db: Session, job: Job) -> None:
    job.status = "completed"
    job.completed_at = utcnow()
    job.locked_at = None
    db.commit()


def fail_database_job(db: Session, job: Job, error: Exception) -> None:
    job.error = str(error)[:2000]
    job.locked_at = None
    if job.attempts >= job.max_attempts:
        job.status = "failed"
    else:
        job.status = "retry"
        job.available_at = utcnow() + timedelta(seconds=min(60, 2**job.attempts))
    db.commit()


def reset_queue_for_tests() -> None:
    global _queue_backend
    _queue_backend = None
