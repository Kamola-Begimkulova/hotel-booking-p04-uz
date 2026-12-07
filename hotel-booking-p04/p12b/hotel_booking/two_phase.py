"""P12b: Ikki fazali kommit (Two-Phase Commit) koordinatori va qarorlar jurnali."""
from __future__ import annotations

from typing import Protocol

import psycopg2


class CoordinatorCrashError(RuntimeError):
    """Koordinator 1-faza va 2-faza orasida to'xtaganda (simulyatsiya) ko'tariladi."""


class TwoPhaseParticipant(Protocol):
    def prepare(self, tx_id: str) -> None: ...
    def commit_prepared(self, tx_id: str) -> None: ...
    def rollback_prepared(self, tx_id: str) -> None: ...


class DecisionLog(Protocol):
    def record(self, tx_id: str, decision: str) -> None: ...
    def get(self, tx_id: str) -> str | None: ...


class InMemoryDecisionLog:
    def __init__(self) -> None:
        self.decisions: dict[str, str] = {}

    def record(self, tx_id: str, decision: str) -> None:
        self.decisions[tx_id] = decision

    def get(self, tx_id: str) -> str | None:
        return self.decisions.get(tx_id)


class PostgresDecisionLog:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def record(self, tx_id: str, decision: str) -> None:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO decisions (tx_id, decision) VALUES (%s, %s) "
                    "ON CONFLICT (tx_id) DO NOTHING",
                    (tx_id, decision),
                )

    def get(self, tx_id: str) -> str | None:
        with psycopg2.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT decision FROM decisions WHERE tx_id = %s", (tx_id,))
                row = cur.fetchone()
                return str(row[0]) if row is not None else None


class TwoPhaseCoordinator:
    """1-faza (PREPARE), qarorni saqlash (decisions), 2-faza (COMMIT PREPARED)."""

    def __init__(self, decision_log: DecisionLog, fail_after_prepare: bool = False) -> None:
        self._decision_log = decision_log
        self.fail_after_prepare = fail_after_prepare

    def execute(self, tx_id: str, participants: list[TwoPhaseParticipant]) -> None:
        prepared: list[TwoPhaseParticipant] = []
        try:
            for participant in participants:
                participant.prepare(tx_id)
                prepared.append(participant)
        except Exception:
            for participant in reversed(prepared):
                try:
                    participant.rollback_prepared(tx_id)
                except Exception:
                    pass
            self._decision_log.record(tx_id, "ABORT")
            raise

        if self.fail_after_prepare:
            raise CoordinatorCrashError("Koordinator 1-faza va 2-faza orasida to'xtadi")

        self._decision_log.record(tx_id, "COMMIT")
        for participant in participants:
            participant.commit_prepared(tx_id)
