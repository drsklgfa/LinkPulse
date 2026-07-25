from __future__ import annotations

import json
import logging
import signal
import time
from threading import Event

from app.config import get_settings
from app.database import SessionLocal
from app.queueing import QUEUE_KEY, claim_database_job, complete_database_job, fail_database_job
from app.services.click_service import process_click_payload, publish_realtime


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("linkpulse.worker")
stop_event = Event()


def process_envelope(job_type: str, payload: dict) -> None:
    if job_type != "click.record":
        raise ValueError(f"Unsupported job type: {job_type}")
    with SessionLocal() as db:
        event = process_click_payload(db, payload)
    if event:
        publish_realtime(event)


def redis_loop() -> bool:
    settings = get_settings()
    if not settings.redis_url:
        return False
    try:
        import redis  # type: ignore[import-not-found]

        client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=2, socket_timeout=5)
        client.ping()
    except Exception as exc:
        logger.warning("Redis unavailable, using database queue: %s", exc)
        return False
    logger.info("Worker connected to Redis queue")
    while not stop_event.is_set():
        try:
            item = client.brpop(QUEUE_KEY, timeout=3)
            if not item:
                continue
            envelope = json.loads(item[1])
            process_envelope(envelope["type"], envelope["payload"])
            logger.info("Completed Redis job %s", envelope.get("id"))
        except Exception:
            logger.exception("Redis job failed")
            time.sleep(1)
    return True


def database_loop() -> None:
    logger.info("Worker using durable database queue")
    while not stop_event.is_set():
        with SessionLocal() as db:
            job = claim_database_job(db)
            if not job:
                stop_event.wait(0.75)
                continue
            try:
                process_envelope(job.type, job.payload)
                complete_database_job(db, job)
                logger.info("Completed database job %s", job.id)
            except Exception as exc:
                logger.exception("Database job %s failed", job.id)
                fail_database_job(db, job, exc)


def shutdown(_signum=None, _frame=None) -> None:
    stop_event.set()


def main() -> None:
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    if not redis_loop():
        database_loop()


if __name__ == "__main__":
    main()
