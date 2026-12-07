"""BookingService: bron qilish qoidalari. Faqat modullarning ochiq shartnomalariga tayanadi."""
from __future__ import annotations

import time

from hotel_booking.notifications import ConfirmationMessage, Notifier
from hotel_booking.payments import PaymentGateway, PaymentRequest
from hotel_booking.rooms import Room, RoomCatalog

from .domain import BookingResult, DateRange, Guest, OverlapRejected, Reservation, ReservationRepository


class BookingService:
    def __init__(
        self,
        rooms: RoomCatalog,
        store: ReservationRepository,
        notifier: Notifier,
        payments: PaymentGateway | None = None,
        slow_step_seconds: float = 0,
    ) -> None:
        self.rooms = rooms
        self.store = store
        self.notifier = notifier
        self.payments = payments
        self.slow_step_seconds = slow_step_seconds

    def find_free_rooms(self, stay: DateRange) -> list[Room]:
        return [room for room in self.rooms.all_rooms() if not self.store.has_overlap(room, stay)]

    def reserve(self, guest: Guest, room: Room, stay: DateRange) -> BookingResult:
        if not stay.is_valid():
            return BookingResult("InvalidDates")
        room_info = self.rooms.check(room.number)
        if not room_info.exists or not room_info.in_service:
            return BookingResult("Unavailable")
        if self.store.has_overlap(room, stay):
            return BookingResult("Unavailable")

        time.sleep(self.slow_step_seconds)  # odatda 0; musobaqa demosi bu qadamni sekinlashtiradi

        booked_room = Room(room.number, room_info.room_type, room_info.nightly_rate, room_info.in_service)
        reservation = Reservation(self.store.next_reservation_id(), guest, booked_room, stay)
        if self.payments is not None:
            total_amount = stay.nights() * room_info.nightly_rate
            payment = self.payments.charge_deposit(PaymentRequest(reservation.id, guest.name, total_amount))
            if not payment.paid:
                return BookingResult("PaymentFailed")

        try:
            self.store.save(reservation)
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
