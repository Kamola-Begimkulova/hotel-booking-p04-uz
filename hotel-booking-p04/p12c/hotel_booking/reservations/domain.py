"""Reservations domeni: ma'lumotlar, qoidalar va ombor shartnomasi."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Protocol

from hotel_booking.rooms import Room


# Yashash muddati: kirish kuni kiradi, chiqish kuni kirmaydi (yarim ochiq oraliq).
@dataclass(frozen=True)
class DateRange:
    check_in: date
    check_out: date

    def is_valid(self) -> bool:
        return self.check_out > self.check_in

    def nights(self) -> int:
        return max(0, (self.check_out - self.check_in).days)

    # Ikki muddat kamida bitta tunni baham ko'rsa, ular kesishadi.
    def overlaps(self, other: DateRange) -> bool:
        return self.check_in < other.check_out and other.check_in < self.check_out


@dataclass(frozen=True)
class Guest:
    name: str
    email: str


class ReservationStatus(Enum):
    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    CANCELLED = "Cancelled"


class Reservation:
    def __init__(
        self,
        reservation_id: str,
        guest: Guest,
        room: Room,
        stay: DateRange,
        status: ReservationStatus = ReservationStatus.CONFIRMED,
        special_request: str = "",
        version_vector: dict[str, int] | None = None,
    ) -> None:
        self.id = reservation_id
        self.guest = guest
        self.room = room
        self.stay = stay
        self.status = status
        self.special_request = special_request
        self.version_vector: dict[str, int] = dict(version_vector or {})

    # Bron so'rovni to'sadi, agar u Pending yoki Confirmed bo'lsa, xona bir xil bo'lsa va kamida bitta tun umumiy bo'lsa.
    def blocks(self, room: Room, stay: DateRange) -> bool:
        return (
            self.status in (ReservationStatus.PENDING, ReservationStatus.CONFIRMED)
            and self.room.number == room.number
            and self.stay.overlaps(stay)
        )

    def cancel(self) -> bool:
        if self.status == ReservationStatus.CANCELLED:
            return False
        self.status = ReservationStatus.CANCELLED
        return True


@dataclass(frozen=True)
class BookingResult:
    outcome: str
    reservation_id: str | None = None

    def __str__(self) -> str:
        return self.outcome if self.reservation_id is None else f"{self.outcome} {self.reservation_id}"


class OverlapRejected(Exception):
    """Ombor yoki baza kesishuvchi tasdiqlangan bronni rad etganda ko'tariladi."""


class IdempotencyConflict(Exception):
    """Bir xil Idempotency-Key boshqa so'rov tarkibi bilan qayta ishlatilganda ko'tariladi."""


# Ombor shartnomasi: BookingService faqat shu interfeysni biladi.
class ReservationRepository(Protocol):
    def next_reservation_id(self) -> str: ...
    def count(self) -> int: ...
    def has_overlap(self, room: Room, stay: DateRange) -> bool: ...
    def save(self, reservation: Reservation) -> None: ...
    def save_idempotent(self, reservation: Reservation, idempotency_key: str, request_hash: str) -> str: ...
    def find(self, reservation_id: str) -> Reservation | None: ...
    def count_confirmed(self, room: Room, stay: DateRange) -> int: ...
