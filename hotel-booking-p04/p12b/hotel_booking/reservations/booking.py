"""BookingService: bron qilish qoidalari, idempotency va modullarning ochiq shartnomalari."""
from __future__ import annotations

import hashlib
import time
from typing import Callable

from hotel_booking.notifications import ConfirmationMessage, Notifier
from hotel_booking.payments import PaymentGateway, PaymentRequest
from hotel_booking.rooms import Room, RoomCatalog

from .domain import (
    BookingResult,
    DateRange,
    Guest,
    IdempotencyConflict,
    OverlapRejected,
    Reservation,
    ReservationRepository,
)


def compute_request_hash(guest: Guest, room: Room, stay: DateRange) -> str:
    payload = f"{guest.name}|{guest.email}|{room.number}|{stay.check_in.isoformat()}|{stay.check_out.isoformat()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class BookingService:
    def __init__(
        self,
        rooms: RoomCatalog,
        store: ReservationRepository,
        notifier: Notifier,
        payments: PaymentGateway | None = None,
        slow_step_seconds: float = 0,
        two_phase_commit: Callable[[Reservation, int, str | None, str | None], None] | None = None,
    ) -> None:
        self.rooms = rooms
        self.store = store
        self.notifier = notifier
        self.payments = payments
        self.slow_step_seconds = slow_step_seconds
        self.two_phase_commit = two_phase_commit

    def find_free_rooms(self, stay: DateRange) -> list[Room]:
        return [room for room in self.rooms.all_rooms() if not self.store.has_overlap(room, stay)]

    def reserve(
        self,
        guest: Guest,
        room: Room,
        stay: DateRange,
        idempotency_key: str | None = None,
    ) -> BookingResult:
        if not stay.is_valid():
            return BookingResult("InvalidDates")
        room_info = self.rooms.check(room.number)
        if not room_info.exists or not room_info.in_service:
            return BookingResult("Unavailable")

        if idempotency_key is None and self.store.has_overlap(room, stay):
            return BookingResult("Unavailable")

        time.sleep(self.slow_step_seconds)  # odatda 0; musobaqa demosi bu qadamni sekinlashtiradi

        booked_room = Room(room.number, room_info.room_type, room_info.nightly_rate, room_info.in_service)
        reservation = Reservation(self.store.next_reservation_id(), guest, booked_room, stay)

        if self.two_phase_commit is not None:
            deposit = stay.nights() * 120
            req_hash = compute_request_hash(guest, room, stay) if idempotency_key is not None else None
            try:
                self.two_phase_commit(reservation, deposit, idempotency_key, req_hash)
            except IdempotencyConflict:
                return BookingResult("IdempotencyConflict")
            except OverlapRejected:
                return BookingResult("Unavailable")
            except Exception:
                return BookingResult("PaymentFailed")
        else:
            if self.payments is not None:
                total_amount = stay.nights() * room_info.nightly_rate
                payment = self.payments.charge_deposit(PaymentRequest(reservation.id, guest.name, total_amount))
                if not payment.paid:
                    return BookingResult("PaymentFailed")

            try:
                if idempotency_key is not None:
                    req_hash = compute_request_hash(guest, room, stay)
                    saved_id = self.store.save_idempotent(reservation, idempotency_key, req_hash)
                    if saved_id != reservation.id:
                        return BookingResult("Accepted", saved_id)
                else:
                    self.store.save(reservation)
            except IdempotencyConflict:
                return BookingResult("IdempotencyConflict")
            except OverlapRejected:
                return BookingResult("Unavailable")

        self.notifier.send_confirmation(
            ConfirmationMessage(
                reservation_id=reservation.id,
                guest_name=guest.name,
                guest_email=guest.email,
                room_number=room.number,
                check_in=stay.check_in,
                check_out=stay.check_out,
            )
        )
        return BookingResult("Accepted", reservation.id)

    def cancel(self, reservation_id: str) -> bool:
        reservation = self.store.find(reservation_id)
        if reservation is None or not reservation.cancel():
            return False
        self.store.save(reservation)
        return True

    def get_reservation(self, reservation_id: str) -> Reservation | None:
        return self.store.find(reservation_id)
