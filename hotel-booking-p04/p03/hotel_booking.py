"""P03 - Mehmonxona bron qilish ilovasi (1-versiya).

python hotel_booking.py          -> oddiy demo
python hotel_booking.py --race   -> ikki mehmon bir vaqtda bitta xonani bron qiladi
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
import sys
import threading
import time


@dataclass(frozen=True)
class DateRange:
    check_in: date
    check_out: date

    def is_valid(self) -> bool:
        return self.check_out > self.check_in

    def overlaps(self, other: DateRange) -> bool:
        return self.check_in < other.check_out and other.check_in < self.check_out


@dataclass(frozen=True)
class Guest:
    name: str
    email: str


@dataclass(frozen=True)
class Room:
    number: str
    type: str


class ReservationStatus(Enum):
    CONFIRMED = "Confirmed"
    CANCELLED = "Cancelled"


class Reservation:
    def __init__(self, reservation_id: str, guest: Guest, room: Room, stay: DateRange) -> None:
        self.id = reservation_id
        self.guest = guest
        self.room = room
        self.stay = stay
        self.status = ReservationStatus.CONFIRMED

    def blocks(self, room: Room, stay: DateRange) -> bool:
        return self.status == ReservationStatus.CONFIRMED and self.room == room and self.stay.overlaps(stay)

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


class ReservationStore:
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


class EmailSender:
    def __init__(self) -> None:
        self.sent = 0

    def send_confirmation(self, reservation: Reservation) -> None:
        self.sent += 1


class BookingService:
    def __init__(
        self,
        rooms: list[Room],
        store: ReservationStore,
        email: EmailSender,
        slow_step_seconds: float = 0,
    ) -> None:
        self.rooms = rooms
        self.store = store
        self.email = email
        self.slow_step_seconds = slow_step_seconds

    def find_free_rooms(self, stay: DateRange) -> list[Room]:
        return [room for room in self.rooms if not self.store.has_overlap(room, stay)]

    def reserve(self, guest: Guest, room: Room, stay: DateRange) -> BookingResult:
        if not stay.is_valid():
            return BookingResult("InvalidDates")
        if self.store.has_overlap(room, stay):
            return BookingResult("Unavailable")

        time.sleep(self.slow_step_seconds)

        reservation = Reservation(f"R{101 + self.store.count()}", guest, room, stay)
        self.store.save(reservation)
        self.email.send_confirmation(reservation)
        return BookingResult("Accepted", reservation.id)

    def cancel(self, reservation_id: str) -> bool:
        reservation = self.store.find(reservation_id)
        return reservation is not None and reservation.cancel()


R7 = Room("R7", "Standard")
R8 = Room("R8", "Deluxe")
MADINA = Guest("Madina", "madina@example.com")
OTABEK = Guest("Otabek", "otabek@example.com")
NILUFAR = Guest("Nilufar", "nilufar@example.com")


def nov(check_in: int, check_out: int) -> DateRange:
    return DateRange(date(2026, 11, check_in), date(2026, 11, check_out))


def names(rooms: list[Room]) -> str:
    return ", ".join(room.number for room in rooms)


def run_demo() -> None:
    store = ReservationStore()
    email = EmailSender()
    service = BookingService([R7, R8], store, email)

    print(f"Bo'sh xonalar 12-14 noy: {names(service.find_free_rooms(nov(12, 14)))}")
    print(f"Madina bron qiladi R7 12-14 noy: {service.reserve(MADINA, R7, nov(12, 14))}")
    print(f"Otabek bron qiladi R7 13-15 noy: {service.reserve(OTABEK, R7, nov(13, 15))}")
    print(f"Nilufar bron qiladi R7 14-16 noy: {service.reserve(NILUFAR, R7, nov(14, 16))}")
    print(f"Otabek bron qiladi R8 15-15 noy: {service.reserve(OTABEK, R8, nov(15, 15))}")
    print(f"Bo'sh xonalar 12-14 noy: {names(service.find_free_rooms(nov(12, 14)))}")
    print(f"Madina bekor qiladi R101: {service.cancel('R101')}")
    print(f"Bo'sh xonalar 12-14 noy: {names(service.find_free_rooms(nov(12, 14)))}")
    print(f"Yuborilgan tasdiq xatlari: {email.sent}")


def run_race() -> None:
    store = ReservationStore()
    service = BookingService([R7, R8], store, EmailSender(), slow_step_seconds=0.5)
    stay = nov(12, 14)
    results: dict[str, BookingResult] = {}

    print("Madina va Otabek ikkalasi bir vaqtda R7 ni 12-14 noyabrga bron qilmoqda...")
    madina_request = threading.Thread(target=lambda: results.update(Madina=service.reserve(MADINA, R7, stay)))
    otabek_request = threading.Thread(target=lambda: results.update(Otabek=service.reserve(OTABEK, R7, stay)))
    madina_request.start()
    time.sleep(0.1)
    otabek_request.start()
    madina_request.join()
    otabek_request.join()

    print(f"Madina: {results['Madina']}")
    print(f"Otabek: {results['Otabek']}")
    confirmed = store.count_confirmed(R7, stay)
    print(f"R7 uchun 12-14 noyabrdagi tasdiqlangan bronlar: {confirmed}")
    print(
        "Ikki marta bron qilindi! Ikkala so'rov ham saqlashdan oldin tekshirib bo'lgan edi."
        if confirmed > 1
        else "R7 faqat bitta mehmonda."
    )


if __name__ == "__main__":
    run_race() if "--race" in sys.argv else run_demo()
