"""P12 Read-Your-Writes yo'naltirgichi: yozishlar Primary ga, o'qishlar Replica yoki 5s oyna ichida Primary ga."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator

from hotel_booking.reservations import DateRange, Reservation, ReservationRepository
from hotel_booking.rooms import Room

_use_primary_reads: ContextVar[bool] = ContextVar("use_primary_reads", default=False)


@contextmanager
def read_routing_scope(use_primary: bool) -> Iterator[None]:
    token = _use_primary_reads.set(use_primary)
    try:
        yield
    finally:
        _use_primary_reads.reset(token)


class RoutingReservationRepository:
    """Barcha yozishlarni Primary ga, o'qishlarni esa kontekstga qarab Replica yoki Primary ga yuboradi."""

    def __init__(self, primary: ReservationRepository, replica: ReservationRepository) -> None:
        self._primary = primary
        self._replica = replica

    def _read_store(self) -> ReservationRepository:
        return self._primary if _use_primary_reads.get() else self._replica

    def next_reservation_id(self) -> str:
        return self._primary.next_reservation_id()

    def count(self) -> int:
        return self._read_store().count()

    def has_overlap(self, room: Room, stay: DateRange) -> bool:
        return self._read_store().has_overlap(room, stay)

    def save(self, reservation: Reservation) -> None:
        self._primary.save(reservation)

    def save_idempotent(self, reservation: Reservation, idempotency_key: str, request_hash: str) -> str:
        return self._primary.save_idempotent(reservation, idempotency_key, request_hash)

    def find(self, reservation_id: str) -> Reservation | None:
        return self._read_store().find(reservation_id)

    def count_confirmed(self, room: Room, stay: DateRange) -> int:
        return self._read_store().count_confirmed(room, stay)
