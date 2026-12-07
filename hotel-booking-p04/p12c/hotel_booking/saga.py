"""P12c: Bron qilish sagasi (Pending -> Charge Card -> Confirm + Outbox) va qayta tiklash."""
from __future__ import annotations

from dataclasses import dataclass

from hotel_booking.notifications.outbox import OutboxNote, OutboxStore
from hotel_booking.reservations import (
    BookingResult,
    DateRange,
    Guest,
    OverlapRejected,
    Reservation,
    ReservationRepository,
    ReservationStatus,
)
from hotel_booking.rooms import Room, RoomCatalog


class CardDeclinedError(Exception):
    """Karta kompaniyasi to'lovni rad etganda ko'tariladi."""


class RefundRefusedError(Exception):
    """Karta kompaniyasi pulni qaytarishni (refund) rad etganda ko'tariladi."""


class SagaCrashError(RuntimeError):
    """Saga to'lovdan keyin to'xtaganda (simulyatsiya) ko'tariladi."""


class CardCompanyClient:
    """Tashqi karta kompaniyasi (2PC yo'q, idempotent request_id bilan ishlaydi)."""

    def __init__(
        self,
        declined_guests: set[str] | None = None,
        refuse_refunds: bool = False,
    ) -> None:
        self.declined_guests = set(declined_guests or set())
        self.refuse_refunds = refuse_refunds
        self.charges: dict[str, tuple[str, int]] = {}
        self.refunds: dict[str, int] = {}

    def charge(self, request_id: str, guest_name: str, amount: int) -> None:
        if request_id in self.charges:
            return
        if guest_name in self.declined_guests:
            raise CardDeclinedError(f"{guest_name} kartasi rad etildi")
        self.charges[request_id] = (guest_name, amount)

    def refund(self, request_id: str, amount: int) -> None:
        if request_id in self.refunds:
            return
        if self.refuse_refunds:
            raise RefundRefusedError(f"{request_id} uchun refund rad etildi")
        self.refunds[request_id] = amount


@dataclass
class SagaRun:
    saga_id: str
    reservation_id: str
    step: str
    status: str
    amount: int
    needs_manual_review: bool = False
    error_detail: str | None = None


class BookingSaga:
    """3 bosqichli bron sagasi: HOLD (Pending) -> CHARGE -> CONFIRM (+ Outbox)."""

    def __init__(
        self,
        rooms: RoomCatalog,
        store: ReservationRepository,
        outbox: OutboxStore,
        card: CardCompanyClient,
        fail_after_charge: bool = False,
    ) -> None:
        self._rooms = rooms
        self._store = store
        self._outbox = outbox
        self._card = card
        self.fail_after_charge = fail_after_charge
        self.runs: dict[str, SagaRun] = {}

    def execute(self, guest: Guest, room: Room, stay: DateRange) -> BookingResult:
        if not stay.is_valid():
            return BookingResult("InvalidDates")
        room_info = self._rooms.check(room.number)
        if not room_info.exists or not room_info.in_service:
            return BookingResult("Unavailable")

        res_id = self._store.next_reservation_id()
        booked_room = Room(room.number, room_info.room_type, room_info.nightly_rate, room_info.in_service)
        reservation = Reservation(res_id, guest, booked_room, stay, status=ReservationStatus.PENDING)
        try:
            self._store.save(reservation)
        except OverlapRejected:
            return BookingResult("Unavailable")

        amount = stay.nights() * 120
        saga = SagaRun(saga_id=f"saga-{res_id}", reservation_id=res_id, step="HOLD", status="HELD", amount=amount)
        self.runs[saga.saga_id] = saga

        try:
            self._card.charge(f"c-{res_id}", guest.name, amount)
        except CardDeclinedError as err:
            reservation.cancel()
            self._store.save(reservation)
            saga.step = "COMPENSATE_HOLD"
            saga.status = "COMPENSATED"
            saga.error_detail = str(err)
            return BookingResult("PaymentFailed")

        saga.step = "CHARGE"
        saga.status = "CHARGED"

        if self.fail_after_charge:
            raise SagaCrashError("Ilova to'lovdan keyin to'xtadi")

        return self._confirm_or_compensate(saga, reservation)

    def recover(self) -> int:
        recovered = 0
        for saga in list(self.runs.values()):
            if saga.status == "CHARGED":
                reservation = self._store.find(saga.reservation_id)
                if reservation is not None:
                    self._confirm_or_compensate(saga, reservation)
                    recovered += 1
        return recovered

    def _confirm_or_compensate(self, saga: SagaRun, reservation: Reservation) -> BookingResult:
        room_info = self._rooms.check(reservation.room.number)
        if room_info.exists and room_info.in_service:
            reservation.status = ReservationStatus.CONFIRMED
            self._store.save(reservation)
            self._outbox.add(
                OutboxNote(
                    note_id=f"note-{reservation.id}",
                    payload={
                        "reservation_id": reservation.id,
                        "guest_name": reservation.guest.name,
                        "guest_email": reservation.guest.email,
                        "room_number": reservation.room.number,
                        "check_in": reservation.stay.check_in.isoformat(),
                        "check_out": reservation.stay.check_out.isoformat(),
                    },
                )
            )
            saga.step = "CONFIRM"
            saga.status = "COMPLETED"
            return BookingResult("Accepted", reservation.id)

        # Xona ta'mirga tushgan -> pulni qaytaramiz (compensating action)
        reservation.cancel()
        self._store.save(reservation)
        try:
            self._card.refund(f"c-{reservation.id}", saga.amount)
            saga.step = "REFUND"
            saga.status = "COMPENSATED"
        except RefundRefusedError as err:
            saga.step = "REFUND"
            saga.status = "NEEDS_MANUAL_REVIEW"
            saga.needs_manual_review = True
            saga.error_detail = str(err)
        return BookingResult("Unavailable")
