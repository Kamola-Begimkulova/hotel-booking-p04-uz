"""P08 - ishga tushirish va ulash (wiring) fayli: PostgreSQL + Redis kesh + so'rov hisoblagichi.

python main.py          -> http://127.0.0.1:5080 veb-ilova
python main.py --demo   -> P06 9 qatorli demo
python main.py --race   -> ikki mehmon bir vaqtda bitta xonani bron qiladi
"""
from __future__ import annotations

import os
import sys
import threading
import time
from datetime import date

import uvicorn

from hotel_booking.api import create_app
from hotel_booking.api_cache import AvailabilityCache, InMemoryAvailabilityCache, RedisAvailabilityCache
from hotel_booking.notifications.internal import EmailSender, QueuedNotifier, SlowEmailSender
from hotel_booking.payments.internal import (
    InMemoryPaymentAccountStore,
    PostgresTwoPhasePaymentParticipant,
    SimulatedPaymentGateway,
)
from hotel_booking.read_routing import RoutingReservationRepository
from hotel_booking.reservations import BookingResult, BookingService, DateRange, Guest, Reservation, ReservationRepository
from hotel_booking.reservations.internal import InMemoryReservationStore, PostgresReservationStore
from hotel_booking.rooms import Room, RoomCatalog, RoomInfo
from hotel_booking.rooms.internal import InMemoryRoomCatalog, PostgresRoomCatalog
from hotel_booking.two_phase import InMemoryDecisionLog, PostgresDecisionLog, TwoPhaseCoordinator

R7 = Room("R7", "Standard", nightly_rate=100)
R8 = Room("R8", "Deluxe", nightly_rate=150)
MADINA = Guest("Madina", "madina@example.com")
OTABEK = Guest("Otabek", "otabek@example.com")
NILUFAR = Guest("Nilufar", "nilufar@example.com")
DEFAULT_DSN = "postgresql://hotel:hotel_password@127.0.0.1:15432/hotel_booking"
DEFAULT_REPLICA_DSN = "postgresql://hotel:hotel_password@127.0.0.1:15433/hotel_booking"
DEFAULT_PAYMENTS_DSN = "postgresql://payments:payments_password@127.0.0.1:15434/payments"
DEFAULT_REDIS_URL = "redis://127.0.0.1:6379/0"


class QueryCounter:
    def __init__(self) -> None:
        self.count = 0

    def inc(self) -> None:
        self.count += 1


class CountingRoomCatalog:
    def __init__(self, inner: RoomCatalog, counter: QueryCounter) -> None:
        self._inner = inner
        self._counter = counter

    def all_rooms(self) -> list[Room]:
        self._counter.inc()
        return self._inner.all_rooms()

    def check(self, room_number: str) -> RoomInfo:
        self._counter.inc()
        return self._inner.check(room_number)


class CountingReservationStore:
    def __init__(self, inner: ReservationRepository, counter: QueryCounter) -> None:
        self._inner = inner
        self._counter = counter

    def next_reservation_id(self) -> str:
        self._counter.inc()
        return self._inner.next_reservation_id()

    def count(self) -> int:
        self._counter.inc()
        return self._inner.count()

    def has_overlap(self, room: Room, stay: DateRange) -> bool:
        self._counter.inc()
        return self._inner.has_overlap(room, stay)

    def save(self, reservation: Reservation) -> None:
        self._counter.inc()
        self._inner.save(reservation)

    def save_idempotent(self, reservation: Reservation, idempotency_key: str, request_hash: str) -> str:
        self._counter.inc()
        return self._inner.save_idempotent(reservation, idempotency_key, request_hash)

    def find(self, reservation_id: str) -> Reservation | None:
        self._counter.inc()
        return self._inner.find(reservation_id)

    def count_confirmed(self, room: Room, stay: DateRange) -> int:
        self._counter.inc()
        return self._inner.count_confirmed(room, stay)


def nov(check_in: int, check_out: int) -> DateRange:
    return DateRange(date(2026, 11, check_in), date(2026, 11, check_out))


def names(rooms: list[Room]) -> str:
    return ", ".join(room.number for room in rooms)


def build_web_app():
    counter = QueryCounter()
    use_2pc = os.getenv("HOTEL_USE_2PC", "1") == "1"
    two_phase_commit = None

    if os.getenv("USE_IN_MEMORY") == "1":
        raw_rooms: RoomCatalog = InMemoryRoomCatalog([R7, R8])
        shared_store = InMemoryReservationStore()
        raw_store: ReservationRepository = RoutingReservationRepository(shared_store, shared_store)
        if use_2pc:
            accounts = InMemoryPaymentAccountStore()
            coordinator = TwoPhaseCoordinator(InMemoryDecisionLog())

            def two_phase_commit(res: Reservation, deposit: int, key: str | None, req_hash: str | None) -> None:
                tx_id = f"tx-{res.id}"
                coordinator.execute(
                    tx_id,
                    [
                        accounts.participant(res.id, res.guest.name, deposit),
                        shared_store.participant(res, key, req_hash),
                    ],
                )
    else:
        dsn = os.getenv("DATABASE_URL", DEFAULT_DSN)
        replica_dsn = os.getenv("REPLICA_DATABASE_URL", DEFAULT_REPLICA_DSN)
        payments_dsn = os.getenv("PAYMENTS_DATABASE_URL", DEFAULT_PAYMENTS_DSN)
        raw_rooms = PostgresRoomCatalog(dsn)
        primary_store = PostgresReservationStore(dsn)
        raw_store = RoutingReservationRepository(
            primary_store,
            PostgresReservationStore(replica_dsn),
        )
        if use_2pc:
            coordinator = TwoPhaseCoordinator(PostgresDecisionLog(dsn))

            def two_phase_commit(res: Reservation, deposit: int, key: str | None, req_hash: str | None) -> None:
                tx_id = f"tx-{res.id}"
                coordinator.execute(
                    tx_id,
                    [
                        PostgresTwoPhasePaymentParticipant(payments_dsn, res.id, res.guest.name, deposit),
                        primary_store.participant(res, key, req_hash),
                    ],
                )

    rooms = CountingRoomCatalog(raw_rooms, counter)
    store = CountingReservationStore(raw_store, counter)
    slow_step = float(os.getenv("HOTEL_SLOW_STEP", "0"))
    email_delay = float(os.getenv("HOTEL_EMAIL_DELAY", "0"))
    queue_size = int(os.getenv("HOTEL_QUEUE_SIZE", "8"))
    inner_sender = SlowEmailSender(email_delay) if email_delay > 0 else EmailSender()
    notifier = QueuedNotifier(inner_sender, max_queue_size=queue_size)

    service = BookingService(
        rooms,
        store,
        notifier,
        payments=SimulatedPaymentGateway(),
        slow_step_seconds=slow_step,
        two_phase_commit=two_phase_commit,
    )

    cache: AvailabilityCache | None
    if os.getenv("NO_CACHE") == "1":
        cache = None
    elif os.getenv("USE_IN_MEMORY") == "1":
        cache = InMemoryAvailabilityCache()
    else:
        cache = RedisAvailabilityCache(os.getenv("REDIS_URL", DEFAULT_REDIS_URL))

    return create_app(
        service,
        cache=cache,
        get_db_queries=lambda: counter.count,
        get_notification_counts=notifier.counts,
        on_shutdown=notifier.drain,
    )


def run_demo() -> None:
    rooms = InMemoryRoomCatalog([R7, R8])
    store = InMemoryReservationStore()
    email = EmailSender()
    payments = SimulatedPaymentGateway()
    service = BookingService(rooms, store, email, payments=payments)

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
    rooms = InMemoryRoomCatalog([R7, R8])
    store = InMemoryReservationStore()
    service = BookingService(rooms, store, EmailSender(), slow_step_seconds=0.5)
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
    print("Ikki marta bron qilindi! Ikkala so'rov ham saqlashdan oldin tekshirib bo'lgan edi."
          if confirmed > 1 else "R7 faqat bitta mehmonda.")


def run_web() -> None:
    port = int(os.getenv("HOTEL_PORT", os.getenv("PORT", "5080")))
    uvicorn.run(build_web_app(), host="127.0.0.1", port=port)


if __name__ == "__main__":
    if "--race" in sys.argv:
        run_race()
    elif "--demo" in sys.argv:
        run_demo()
    else:
        run_web()
