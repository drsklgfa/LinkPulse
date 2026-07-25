from __future__ import annotations

import json
import threading
import time
from typing import Any, Protocol

from app.config import get_settings


class CacheBackend(Protocol):
    name: str

    def get_json(self, key: str) -> dict[str, Any] | None: ...
    def set_json(self, key: str, value: dict[str, Any], ttl: int) -> None: ...
    def delete(self, key: str) -> None: ...
    def ping(self) -> bool: ...


class MemoryCache:
    name = "memory"

    def __init__(self) -> None:
        self._items: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()

    def get_json(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._items.get(key)
            if not item:
                return None
            expires_at, raw = item
            if expires_at < time.time():
                self._items.pop(key, None)
                return None
        return json.loads(raw)

    def set_json(self, key: str, value: dict[str, Any], ttl: int) -> None:
        with self._lock:
            self._items[key] = (time.time() + ttl, json.dumps(value, default=str))

    def delete(self, key: str) -> None:
        with self._lock:
            self._items.pop(key, None)

    def ping(self) -> bool:
        return True


class RedisCache:
    name = "redis"

    def __init__(self, url: str) -> None:
        import redis  # type: ignore[import-not-found]

        self.client = redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=1.5, socket_timeout=2)

    def get_json(self, key: str) -> dict[str, Any] | None:
        raw = self.client.get(key)
        return json.loads(raw) if raw else None

    def set_json(self, key: str, value: dict[str, Any], ttl: int) -> None:
        self.client.setex(key, ttl, json.dumps(value, default=str))

    def delete(self, key: str) -> None:
        self.client.delete(key)

    def ping(self) -> bool:
        return bool(self.client.ping())


_memory_cache = MemoryCache()
_cache_backend: CacheBackend | None = None


def get_cache() -> CacheBackend:
    global _cache_backend
    if _cache_backend is not None:
        return _cache_backend
    settings = get_settings()
    if settings.redis_url:
        try:
            backend = RedisCache(settings.redis_url)
            backend.ping()
            _cache_backend = backend
            return backend
        except Exception:
            pass
    _cache_backend = _memory_cache
    return _cache_backend


def reset_cache_for_tests() -> None:
    global _cache_backend
    _cache_backend = None
