"""Bo'sh xonalar qidiruvi uchun cache-aside (Redis va xotira variantlari)."""
from __future__ import annotations

import json
import time
from datetime import date
from typing import Protocol

import redis


class AvailabilityCache(Protocol):
    def get(self, check_in: date, check_out: date) -> list[dict[str, object]] | None: ...
    def set(self, check_in: date, check_out: date, rooms: list[dict[str, object]], ttl_seconds: int = 30) -> None: ...
    def bump_version(self) -> int: ...


class InMemoryAvailabilityCache:
    """Testlar va Redis bo'lmagan muhit uchun TTL va versiyali xotira keshi."""

    def __init__(self) -> None:
        self._version = 1
        self._entries: dict[str, tuple[float, list[dict[str, object]]]] = {}

    def _key(self, check_in: date, check_out: date) -> str:
        return f"availability:v{self._version}:{check_in.isoformat()}:{check_out.isoformat()}"

    def get(self, check_in: date, check_out: date) -> list[dict[str, object]] | None:
        key = self._key(check_in, check_out)
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires_at, rooms = entry
        if time.monotonic() > expires_at:
            del self._entries[key]
            return None
        return [dict(r) for r in rooms]

    def set(self, check_in: date, check_out: date, rooms: list[dict[str, object]], ttl_seconds: int = 30) -> None:
        key = self._key(check_in, check_out)
        self._entries[key] = (time.monotonic() + ttl_seconds, [dict(r) for r in rooms])

    def bump_version(self) -> int:
        self._version += 1
        return self._version


class RedisAvailabilityCache:
    """Redis cache-aside: kalit availability:v{version}:{checkIn}:{checkOut}, TTL 30s."""

    VERSION_KEY = "availability:version"

    def __init__(self, url: str = "redis://localhost:6379/0") -> None:
        self._client = redis.Redis.from_url(url, decode_responses=True)

    def _current_version(self) -> int:
        raw = self._client.get(self.VERSION_KEY)
        if raw is None:
            self._client.set(self.VERSION_KEY, "1", nx=True)
            return 1
        return int(raw)

    def _key(self, check_in: date, check_out: date) -> str:
        version = self._current_version()
        return f"availability:v{version}:{check_in.isoformat()}:{check_out.isoformat()}"

    def get(self, check_in: date, check_out: date) -> list[dict[str, object]] | None:
        raw = self._client.get(self._key(check_in, check_out))
        if raw is None:
            return None
        return json.loads(raw)

    def set(self, check_in: date, check_out: date, rooms: list[dict[str, object]], ttl_seconds: int = 30) -> None:
        self._client.setex(self._key(check_in, check_out), ttl_seconds, json.dumps(rooms))

    def bump_version(self) -> int:
        return int(self._client.incr(self.VERSION_KEY))
