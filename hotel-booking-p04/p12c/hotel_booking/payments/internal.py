"""Payments modulining ichki kodi: simulyatsiya va 2PC to'lov omborlari."""
from __future__ import annotations

import threading

import psycopg2

from hotel_booking.two_phase import TwoPhaseParticipant

from . import PaymentRequest, PaymentResult


class InsufficientFundsError(Exception):
    """Mehmon hisobida depozit uchun mablag' yetarli bo'lmaganda ko'tariladi."""


class SimulatedPaymentGateway:
    def __init__(self, deposit_rate: float = 0.30, should_succeed: bool = True) -> None:
        self.deposit_rate = deposit_rate
        self.should_succeed = should_succeed
        self.charges: list[tuple[str, int]] = []

    def charge_deposit(self, request: PaymentRequest) -> PaymentResult:
        deposit = round(request.total_amount * self.deposit_rate)
        if not self.should_succeed:
            return PaymentResult(paid=False, deposit_amount=0)
        self.charges.append((request.reservation_id, deposit))
        return PaymentResult(paid=True, deposit_amount=deposit)


class InMemoryPaymentAccountStore:
    """Xotiradagi hisoblar va to'lovlar (2PC prepare/commit/rollback ni qo'llab-quvvatlaydi)."""

    def __init__(self, initial_balances: dict[str, int] | None = None) -> None:
        self._lock = threading.Lock()
        self._balances: dict[str, int] = dict(
            initial_balances or {"Madina": 1000, "Otabek": 1000, "Nilufar": 1000}
        )
        self.payments: list[tuple[str, str, int]] = []  # (reservation_id, guest_name, amount)
        self._staged: dict[str, tuple[str, str, int]] = {}  # tx_id -> (reservation_id, guest_name, amount)

    def balance_of(self, guest_name: str) -> int:
        with self._lock:
            return self._balances.get(guest_name, 0)

    def has_prepared(self, tx_id: str) -> bool:
        with self._lock:
            return tx_id in self._staged

    def participant(self, reservation_id: str, guest_name: str, amount: int) -> TwoPhaseParticipant:
        store = self

        class _Participant:
            def prepare(self, tx_id: str) -> None:
                with store._lock:
                    available = store._balances.get(guest_name, 0)
                    reserved_in_flight = sum(
                        amt for (_rid, g, amt) in store._staged.values() if g == guest_name
                    )
                    if available - reserved_in_flight < amount:
                        raise InsufficientFundsError(f"{guest_name} hisobida mablag' yetarli emas")
                    store._staged[tx_id] = (reservation_id, guest_name, amount)

            def commit_prepared(self, tx_id: str) -> None:
                with store._lock:
                    item = store._staged.pop(tx_id, None)
                    if item is None:
                        return
                    rid, g_name, amt = item
                    store._balances[g_name] = store._balances.get(g_name, 0) - amt
                    store.payments.append((rid, g_name, amt))

            def rollback_prepared(self, tx_id: str) -> None:
                with store._lock:
                    store._staged.pop(tx_id, None)

        return _Participant()


class PostgresTwoPhasePaymentParticipant:
    """PostgreSQL payments-db uchun haqiqiy PREPARE TRANSACTION ishtirokchisi."""

    def __init__(self, dsn: str, reservation_id: str, guest_name: str, amount: int) -> None:
        self._dsn = dsn
        self._reservation_id = reservation_id
        self._guest_name = guest_name
        self._amount = amount

    def prepare(self, tx_id: str) -> None:
        conn = psycopg2.connect(self._dsn)
        try:
            conn.autocommit = False
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE accounts SET balance = balance - %s "
                    "WHERE guest_name = %s AND balance >= %s RETURNING balance",
                    (self._amount, self._guest_name, self._amount),
                )
                if cur.fetchone() is None:
                    conn.rollback()
                    raise InsufficientFundsError(f"{self._guest_name} hisobida mablag' yetarli emas")
                cur.execute(
                    "INSERT INTO payments (id, reservation_id, guest_name, amount, status) "
                    "VALUES (%s, %s, %s, %s, 'Paid')",
                    (f"PAY-{self._reservation_id}", self._reservation_id, self._guest_name, self._amount),
                )
                cur.execute("PREPARE TRANSACTION %s", (tx_id,))
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def commit_prepared(self, tx_id: str) -> None:
        conn = psycopg2.connect(self._dsn)
        try:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute("COMMIT PREPARED %s", (tx_id,))
        finally:
            conn.close()

    def rollback_prepared(self, tx_id: str) -> None:
        conn = psycopg2.connect(self._dsn)
        try:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute("ROLLBACK PREPARED %s", (tx_id,))
        finally:
            conn.close()
