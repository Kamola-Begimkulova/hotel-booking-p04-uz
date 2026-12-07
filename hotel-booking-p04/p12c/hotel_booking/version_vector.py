"""P12c: Version Vector (har bir mashina uchun hisoblagich) va to'qnashuvlar (clashes) jurnali."""
from __future__ import annotations

from dataclasses import dataclass
import json

import psycopg2


def dominates(a: dict[str, int], b: dict[str, int]) -> bool:
    """Agar a vektor b dan qat'iy yangiroq bo'lsa True qaytaradi."""
    keys = set(a.keys()) | set(b.keys())
    all_ge = all(a.get(k, 0) >= b.get(k, 0) for k in keys)
    any_gt = any(a.get(k, 0) > b.get(k, 0) for k in keys)
    return all_ge and any_gt


def compare_vectors(incoming: dict[str, int], current: dict[str, int]) -> str:
    """'newer', 'stale', yoki 'clash' qaytaradi."""
    if dominates(incoming, current):
        return "newer"
    if incoming == current or dominates(current, incoming):
        return "stale"
    return "clash"


@dataclass(frozen=True)
class ClashRecord:
    reservation_id: str
    incoming_request: str
    incoming_vector: dict[str, int]
    existing_request: str
    existing_vector: dict[str, int]


class InMemoryClashStore:
    def __init__(self) -> None:
        self.clashes: list[ClashRecord] = []

    def record(self, clash: ClashRecord) -> None:
        self.clashes.append(clash)


class PostgresClashStore:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def record(self, clash: ClashRecord) -> None:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO clashes (reservation_id, incoming_request, incoming_vector, existing_request, existing_vector) "
                    "VALUES (%s, %s, %s::jsonb, %s, %s::jsonb)",
                    (
                        clash.reservation_id,
                        clash.incoming_request,
                        json.dumps(clash.incoming_vector),
                        clash.existing_request,
                        json.dumps(clash.existing_vector),
                    ),
                )
