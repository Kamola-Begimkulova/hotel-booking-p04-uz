"""Saqlash: BookingService faqat ReservationRepository ni biladi, ro'yxat yoki bazani emas."""
from __future__ import annotations

from typing import Protocol

from .domain import DateRange, Reservation, Room


# Interfeys: BookingService'ga kerak bo'lgan hamma narsa shu yerda. P07 da PostgreSQL shu shartnomani bajaradi.
class ReservationRepository(Protocol):
    def count(self) -> int: ...
    def has_overlap(self, room: Room, stay: DateRange) -> bool: ...
    def save(self, reservation: Reservation) -> None: ...
    def find(self, reservation_id: str) -> Reservation | None: ...
    def count_confirmed(self, room: Room, stay: DateRange) -> int: ...


# Bronlarni xotiradagi ro'yxatda saqlaydi (P03 dagi ReservationStore ning o'zi).
class InMemoryReservationStore:
    def __init__(self) -> None:
        self._rows: list[Reservation] = []

    def count(self) -> int:
        return len(self._rows)

    def has_overlap(self, room: Room, stay: DateRange) -> bool:
        return any(row.blocks(room, stay) for row in self._rows)

    def save(self, reservation: Reservation) -> None:
        self._rows.append(reservation)

    def find(self, reservation_id: str) -> Reservation | None:
        return next((row for row in self._rows if row.id == reservation_id), None)

    def count_confirmed(self, room: Room, stay: DateRange) -> int:
        return sum(1 for row in self._rows if row.blocks(room, stay))
