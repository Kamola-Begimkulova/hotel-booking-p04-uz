"""P12c: Transactional Outbox, Message Broker, Relay va Idempotent Email Service."""
from __future__ import annotations

from dataclasses import dataclass
import json
import threading
from typing import Protocol

import psycopg2
import redis


@dataclass
class OutboxNote:
    note_id: str
    payload: dict[str, object]
    sent: bool = False


class OutboxStore(Protocol):
    def add(self, note: OutboxNote) -> None: ...
    def pending(self) -> list[OutboxNote]: ...
    def mark_sent(self, note_id: str) -> None: ...


class InMemoryOutboxStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._notes: list[OutboxNote] = []

    def add(self, note: OutboxNote) -> None:
        with self._lock:
            self._notes.append(note)

    def pending(self) -> list[OutboxNote]:
        with self._lock:
            return [n for n in self._notes if not n.sent]

    def mark_sent(self, note_id: str) -> None:
        with self._lock:
            for note in self._notes:
                if note.note_id == note_id:
                    note.sent = True
                    return

    def all_notes(self) -> list[OutboxNote]:
        with self._lock:
            return list(self._notes)


class PostgresOutboxStore:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def add(self, note: OutboxNote) -> None:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO outbox (note_id, payload) VALUES (%s, %s::jsonb) "
                    "ON CONFLICT (note_id) DO NOTHING",
                    (note.note_id, json.dumps(note.payload)),
                )

    def pending(self) -> list[OutboxNote]:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT note_id, payload FROM outbox WHERE sent_at IS NULL ORDER BY id")
                return [OutboxNote(note_id=row[0], payload=row[1], sent=False) for row in cur.fetchall()]

    def mark_sent(self, note_id: str) -> None:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE outbox SET sent_at = NOW() WHERE note_id = %s", (note_id,))


class MessageBroker(Protocol):
    def publish(self, stream: str, note: OutboxNote) -> None: ...


class InMemoryBroker:
    def __init__(self) -> None:
        self.streams: dict[str, list[OutboxNote]] = {}

    def publish(self, stream: str, note: OutboxNote) -> None:
        self.streams.setdefault(stream, []).append(note)

    def read_all(self, stream: str) -> list[OutboxNote]:
        return list(self.streams.get(stream, []))


class RedisStreamBroker:
    def __init__(self, url: str = "redis://localhost:6380/0") -> None:
        self._client = redis.Redis.from_url(url, decode_responses=True)

    def publish(self, stream: str, note: OutboxNote) -> None:
        self._client.xadd(stream, {"note_id": note.note_id, "payload": json.dumps(note.payload)})


class IdempotentEmailService:
    """Xuddi shu note_id kelganda qayta yubormasdan o'tkazib yuboradi (skip)."""

    def __init__(self, dsn: str | None = None) -> None:
        self._dsn = dsn
        self._handled: set[str] = set()
        self.sent_emails: list[OutboxNote] = []

    def handle(self, note: OutboxNote) -> bool:
        if self._dsn is not None:
            with psycopg2.connect(self._dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO emails (note_id, reservation_id, guest_email) "
                        "VALUES (%s, %s, %s) ON CONFLICT (note_id) DO NOTHING",
                        (
                            note.note_id,
                            str(note.payload.get("reservation_id", "")),
                            str(note.payload.get("guest_email", "")),
                        ),
                    )
                    if cur.rowcount == 0:
                        return False
        else:
            if note.note_id in self._handled:
                return False
            self._handled.add(note.note_id)

        self.sent_emails.append(note)
        return True


class OutboxRelay:
    """Outbox dan o'qib, avval brokerga yozadi, keyin sent deb belgilaydi."""

    def __init__(
        self,
        outbox: OutboxStore,
        broker: MessageBroker,
        email_service: IdempotentEmailService | None = None,
        stream_name: str = "notes",
    ) -> None:
        self._outbox = outbox
        self._broker = broker
        self._email_service = email_service
        self._stream = stream_name

    def relay_once(self) -> int:
        count = 0
        for note in self._outbox.pending():
            self._broker.publish(self._stream, note)
            self._outbox.mark_sent(note.note_id)
            if self._email_service is not None:
                self._email_service.handle(note)
            count += 1
        return count
