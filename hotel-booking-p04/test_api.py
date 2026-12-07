"""P07–P10 API testlari (FastAPI TestClient orqali). Ishga tushirish: python -m unittest -v"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import time
import unittest

from fastapi.testclient import TestClient

from hotel_booking.api import create_app
from hotel_booking.api_cache import InMemoryAvailabilityCache
from hotel_booking.notifications.internal import EmailSender, QueuedNotifier, SlowEmailSender
from hotel_booking.notifications.outbox import (
    IdempotentEmailService,
    InMemoryBroker,
    InMemoryOutboxStore,
    OutboxNote,
    OutboxRelay,
)
from hotel_booking.payments.internal import InMemoryPaymentAccountStore, SimulatedPaymentGateway
from hotel_booking.read_routing import RoutingReservationRepository
from hotel_booking.reservations import BookingService, DateRange, Guest, OverlapRejected, Reservation, ReservationStatus
from hotel_booking.reservations.internal import InMemoryReservationStore
from hotel_booking.retry import retry_with_jitter
from hotel_booking.rooms import Room
from hotel_booking.rooms.internal import InMemoryRoomCatalog
from hotel_booking.saga import BookingSaga, CardCompanyClient, SagaCrashError
from hotel_booking.two_phase import CoordinatorCrashError, InMemoryDecisionLog, TwoPhaseCoordinator
from hotel_booking.version_vector import InMemoryClashStore

R7 = Room("R7", "Standard", nightly_rate=100)
R8 = Room("R8", "Deluxe", nightly_rate=150)


class ApiTests(unittest.TestCase):
    def setUp(self):
        rooms = InMemoryRoomCatalog([R7, R8])
        store = InMemoryReservationStore()
        service = BookingService(rooms, store, EmailSender(), payments=SimulatedPaymentGateway())
        self.cache = InMemoryAvailabilityCache()
        self.client = TestClient(create_app(service, cache=self.cache))

    # 1 - Qidiruv: 200 OK (va limit/after sahifalash)
    def test_search_free_rooms_returns_200(self):
        res = self.client.get("/rooms/free?check_in=2026-11-12&check_out=2026-11-14&limit=1")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual([r["number"] for r in body["rooms"]], ["R7"])
        self.assertEqual(body["next_after"], "R7")

        res_next = self.client.get("/rooms/free?check_in=2026-11-12&check_out=2026-11-14&limit=1&after=R7")
        self.assertEqual(res_next.status_code, 200)
        self.assertEqual([r["number"] for r in res_next.json()["rooms"]], ["R8"])
        self.assertIsNone(res_next.json()["next_after"])

    # 2 - Bron: 201 Created, keyin to'qnashuvda 409 Conflict
    def test_book_returns_201_then_409_on_overlap(self):
        first = self.client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()["id"], "R101")

        second = self.client.post(
            "/reservations",
            json={
                "guest_name": "Otabek",
                "guest_email": "otabek@example.com",
                "room_number": "R7",
                "check_in": "2026-11-13",
                "check_out": "2026-11-15",
            },
        )
        self.assertEqual(second.status_code, 409)

    # 3 - Noto'g'ri sanalar: 400 Bad Request
    def test_book_invalid_dates_returns_400(self):
        res = self.client.post(
            "/reservations",
            json={
                "guest_name": "Otabek",
                "guest_email": "otabek@example.com",
                "room_number": "R8",
                "check_in": "2026-11-15",
                "check_out": "2026-11-15",
            },
        )
        self.assertEqual(res.status_code, 400)

    # 4 - Bekor qilish: 204 No Content, keyin 404 Not Found
    def test_cancel_returns_204_then_404(self):
        created = self.client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        res_id = created.json()["id"]

        deleted = self.client.delete(f"/reservations/{res_id}")
        self.assertEqual(deleted.status_code, 204)

        again = self.client.delete(f"/reservations/{res_id}")
        self.assertEqual(again.status_code, 404)

    # 5 - P08: takroriy qidiruvda kesh hit bo'ladi va /stats hisoblaydi
    def test_cache_hits_on_repeated_search(self):
        url = "/rooms/free?check_in=2026-11-12&check_out=2026-11-14"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(url).status_code, 200)

        stats = self.client.get("/stats").json()
        self.assertEqual(stats["searches"], 2)
        self.assertEqual(stats["cache_misses"], 1)
        self.assertEqual(stats["cache_hits"], 1)

    # 6 - P08: bron qilish va bekor qilish keshni darhol yangilaydi (invalidatsiya)
    def test_booking_and_cancel_invalidate_cache(self):
        url = "/rooms/free?check_in=2026-11-12&check_out=2026-11-14"
        before = [r["number"] for r in self.client.get(url).json()["rooms"]]
        self.assertEqual(before, ["R7", "R8"])

        booked = self.client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        self.assertEqual(booked.status_code, 201)

        after_book = [r["number"] for r in self.client.get(url).json()["rooms"]]
        self.assertEqual(after_book, ["R8"])

        cancelled = self.client.delete(f"/reservations/{booked.json()['id']}")
        self.assertEqual(cancelled.status_code, 204)

        after_cancel = [r["number"] for r in self.client.get(url).json()["rooms"]]
        self.assertEqual(after_cancel, ["R7", "R8"])

    # 7 - P09: bir vaqtda kelgan ikkita bron so'rovidan faqat bittasi 201 oladi, ikkinchisi 409
    def test_concurrent_bookings_only_one_succeeds(self):
        rooms = InMemoryRoomCatalog([R7, R8])
        store = InMemoryReservationStore()
        service = BookingService(
            rooms,
            store,
            EmailSender(),
            payments=SimulatedPaymentGateway(),
            slow_step_seconds=0.1,
        )
        client = TestClient(create_app(service, cache=InMemoryAvailabilityCache()))

        def book(name: str, email: str) -> int:
            res = client.post(
                "/reservations",
                json={
                    "guest_name": name,
                    "guest_email": email,
                    "room_number": "R7",
                    "check_in": "2026-11-12",
                    "check_out": "2026-11-14",
                },
            )
            return res.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(book, "Madina", "madina@example.com")
            f2 = pool.submit(book, "Otabek", "otabek@example.com")
            statuses = sorted([f1.result(), f2.result()])

        self.assertEqual(statuses, [201, 409])

    # 8 - P09: ombor darajasida to'g'ridan-to'g'ri kesishuv saqlash OverlapRejected bilan rad etiladi
    def test_store_rejects_overlap_directly_with_overlap_rejected(self):
        store = InMemoryReservationStore()
        stay1 = DateRange(date(2026, 11, 12), date(2026, 11, 14))
        stay2 = DateRange(date(2026, 11, 13), date(2026, 11, 15))
        store.save(Reservation("R101", Guest("Madina", "madina@example.com"), R7, stay1))
        with self.assertRaises(OverlapRejected):
            store.save(Reservation("R102", Guest("Otabek", "otabek@example.com"), R7, stay2))

    # 9 - P10: sekin pochta serverida ham navbat tufayli bron darhol 201 qaytaradi
    def test_queued_notifier_makes_booking_fast_while_sender_is_slow(self):
        rooms = InMemoryRoomCatalog([R7, R8])
        store = InMemoryReservationStore()
        notifier = QueuedNotifier(SlowEmailSender(delay_seconds=0.3), max_queue_size=8)
        service = BookingService(rooms, store, notifier, payments=SimulatedPaymentGateway())
        client = TestClient(create_app(service, get_notification_counts=notifier.counts))

        t0 = time.perf_counter()
        res = client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        elapsed = time.perf_counter() - t0
        self.assertEqual(res.status_code, 201)
        self.assertLess(elapsed, 0.2)

        notifier.drain(timeout=5.0)
        stats = client.get("/stats").json()["notifications"]
        self.assertEqual(stats["queued"], 1)
        self.assertEqual(stats["completed"], 1)
        self.assertEqual(stats["rejected"], 0)
        self.assertEqual(stats["in_flight"], 0)

    # 10 - P10: navbat to'lganda backpressure xabarni rad etadi (rejected), lekin hamma bron 201 bo'ladi
    def test_bounded_queue_counts_rejected_when_full_while_booking_succeeds(self):
        rooms = InMemoryRoomCatalog([R7, R8])
        store = InMemoryReservationStore()
        notifier = QueuedNotifier(SlowEmailSender(delay_seconds=0.2), max_queue_size=2)
        service = BookingService(rooms, store, notifier, payments=SimulatedPaymentGateway())
        client = TestClient(create_app(service, get_notification_counts=notifier.counts))

        for day in range(1, 7):
            res = client.post(
                "/reservations",
                json={
                    "guest_name": f"Guest-{day}",
                    "guest_email": f"g{day}@example.com",
                    "room_number": "R7",
                    "check_in": f"2026-12-{day:02d}",
                    "check_out": f"2026-12-{day + 1:02d}",
                },
            )
            self.assertEqual(res.status_code, 201)

        notifier.drain(timeout=5.0)
        stats = client.get("/stats").json()["notifications"]
        self.assertEqual(stats["queued"] + stats["rejected"], 6)
        self.assertGreater(stats["rejected"], 0)
        self.assertEqual(stats["completed"], stats["queued"])

    # 11 - P10: ilova to'xtaganda (shutdown) drain qolgan xabarlarni yuborib tugatadi
    def test_drain_flushes_pending_notifications_on_shutdown(self):
        rooms = InMemoryRoomCatalog([R7, R8])
        store = InMemoryReservationStore()
        notifier = QueuedNotifier(SlowEmailSender(delay_seconds=0.05), max_queue_size=8)
        service = BookingService(rooms, store, notifier, payments=SimulatedPaymentGateway())
        with TestClient(create_app(service, get_notification_counts=notifier.counts, on_shutdown=notifier.drain)) as c:
            for day in range(1, 4):
                res = c.post(
                    "/reservations",
                    json={
                        "guest_name": f"Guest-{day}",
                        "guest_email": f"g{day}@example.com",
                        "room_number": "R7",
                        "check_in": f"2027-01-{day:02d}",
                        "check_out": f"2027-01-{day + 1:02d}",
                    },
                )
                self.assertEqual(res.status_code, 201)

        counts = notifier.counts()
        self.assertEqual(counts.completed, 3)
        self.assertEqual(counts.in_flight, 0)

    # 12 - P11: yo'qolgan javobdan keyin Idempotency-Key bilan qayta urinish 409 emas, birinchi R101 ni qaytaradi
    def test_idempotent_retry_returns_same_booking_instead_of_409(self):
        payload = {
            "guest_name": "Madina",
            "guest_email": "madina@example.com",
            "room_number": "R7",
            "check_in": "2026-11-12",
            "check_out": "2026-11-14",
        }
        headers = {"Idempotency-Key": "k-7f3a"}
        first = self.client.post("/reservations", json=payload, headers=headers)
        second = self.client.post("/reservations", json=payload, headers=headers)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.json()["id"], second.json()["id"])

    # 13 - P11: bir xil Idempotency-Key boshqa so'rov tarkibi bilan yuborilsa 422 qaytaradi
    def test_reused_idempotency_key_with_different_payload_returns_422(self):
        headers = {"Idempotency-Key": "k-7f3a"}
        first = self.client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
            headers=headers,
        )
        self.assertEqual(first.status_code, 201)

        different = self.client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R8",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
            headers=headers,
        )
        self.assertEqual(different.status_code, 422)

    # 14 - P11: retry helper exponential backoff + full jitter va deadline ga amal qiladi
    def test_retry_helper_uses_backoff_jitter_and_respects_deadline(self):
        now = [0.0]
        sleeps: list[float] = []
        attempts = [0]

        def clock() -> float:
            return now[0]

        def sleep_fn(dt: float) -> None:
            sleeps.append(dt)
            now[0] += dt

        def always_fails() -> None:
            attempts[0] += 1
            raise RuntimeError("vaqtinchalik tarmoq xatosi")

        with self.assertRaises(RuntimeError):
            retry_with_jitter(
                always_fails,
                max_attempts=10,
                base_delay=0.1,
                max_delay=0.5,
                deadline_seconds=0.35,
                clock=clock,
                sleep_fn=sleep_fn,
                uniform_fn=lambda _a, b: b,
            )

        self.assertLess(attempts[0], 10)
        self.assertAlmostEqual(sum(sleeps), 0.35, places=6)

    # 15 - P12: cookiesiz GET /reservations/{id} replikadan o'qiydi (replika kechiksa 404 chiqadi)
    def test_get_reservation_reads_from_replica_when_no_cookie(self):
        primary = InMemoryReservationStore()
        replica = InMemoryReservationStore()
        primary.save(Reservation("R101", Guest("Madina", "madina@example.com"), R7, DateRange(date(2026, 11, 12), date(2026, 11, 14))))
        service = BookingService(InMemoryRoomCatalog([R7, R8]), RoutingReservationRepository(primary, replica), EmailSender())
        client = TestClient(create_app(service))

        res = client.get("/reservations/R101")
        self.assertEqual(res.status_code, 404)

    # 16 - P12: bron qilgandan keyin read_your_writes cookie 5 soniya davomida Primary ga yo'naltiradi
    def test_read_your_writes_cookie_routes_to_primary_for_5_seconds(self):
        primary = InMemoryReservationStore()
        replica = InMemoryReservationStore()  # replika hali yangilanmagan (kechikkan)
        now = [1000.0]
        service = BookingService(InMemoryRoomCatalog([R7, R8]), RoutingReservationRepository(primary, replica), EmailSender())
        client = TestClient(create_app(service, clock=lambda: now[0]))

        created = client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        self.assertEqual(created.status_code, 201)
        self.assertIn("read_your_writes", created.cookies)

        # Cookie bilan 5 soniya ichida replika bo'sh bo'lsa ham Primary dan 200 OK oladi
        now[0] = 1002.0
        seen = client.get(f"/reservations/{created.json()['id']}")
        self.assertEqual(seen.status_code, 200)
        self.assertEqual(seen.json()["guest_name"], "Madina")

    # 17 - P12: 5 soniyalik oyna tugagach o'qish yana Replikaga qaytadi
    def test_expired_read_your_writes_cookie_routes_back_to_replica(self):
        primary = InMemoryReservationStore()
        replica = InMemoryReservationStore()
        now = [1000.0]
        service = BookingService(InMemoryRoomCatalog([R7, R8]), RoutingReservationRepository(primary, replica), EmailSender())
        client = TestClient(create_app(service, clock=lambda: now[0]))

        created = client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        res_id = created.json()["id"]

        # 6 soniya o'tdi -> oyna tugagan, o'qish replikaga boradi (bo'sh replikada 404)
        now[0] = 1006.0
        after_window = client.get(f"/reservations/{res_id}")
        self.assertEqual(after_window.status_code, 404)

    # 18 - P12: noma'lum bron id si 404 qaytaradi
    def test_get_unknown_reservation_returns_404(self):
        res = self.client.get("/reservations/R999")
        self.assertEqual(res.status_code, 404)

    # 19 - P12b: 2PC ikkala bazaga ham yozadi (bron + 240 EUR depozit + COMMIT qarori)
    def test_two_phase_commits_both_booking_and_deposit(self):
        store = InMemoryReservationStore()
        accounts = InMemoryPaymentAccountStore({"Madina": 1000})
        decisions = InMemoryDecisionLog()
        coordinator = TwoPhaseCoordinator(decisions)

        def commit_both(res: Reservation, deposit: int, key: str | None, req_hash: str | None) -> None:
            coordinator.execute(
                f"tx-{res.id}",
                [accounts.participant(res.id, res.guest.name, deposit), store.participant(res, key, req_hash)],
            )

        service = BookingService(InMemoryRoomCatalog([R7, R8]), store, EmailSender(), two_phase_commit=commit_both)
        client = TestClient(create_app(service))

        res = client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(store.count(), 1)
        self.assertEqual(accounts.balance_of("Madina"), 760)
        self.assertEqual(decisions.get("tx-R101"), "COMMIT")

    # 20 - P12b: pul yetarli bo'lmasa 2PC ikkalasini ham bekor qiladi (neither)
    def test_two_phase_rolls_back_both_when_payment_fails(self):
        store = InMemoryReservationStore()
        accounts = InMemoryPaymentAccountStore({"Madina": 100})  # 240 dan kam
        decisions = InMemoryDecisionLog()
        coordinator = TwoPhaseCoordinator(decisions)

        def commit_both(res: Reservation, deposit: int, key: str | None, req_hash: str | None) -> None:
            coordinator.execute(
                f"tx-{res.id}",
                [accounts.participant(res.id, res.guest.name, deposit), store.participant(res, key, req_hash)],
            )

        service = BookingService(InMemoryRoomCatalog([R7, R8]), store, EmailSender(), two_phase_commit=commit_both)
        client = TestClient(create_app(service))

        res = client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        self.assertEqual(res.status_code, 402)
        self.assertEqual(store.count(), 0)
        self.assertEqual(accounts.balance_of("Madina"), 100)
        self.assertEqual(decisions.get("tx-R101"), "ABORT")

    # 21 - P12b: xona band bo'lsa 2PC to'lovni ham qaytaradi (pul yechilmaydi)
    def test_two_phase_rolls_back_payment_when_room_overlaps(self):
        store = InMemoryReservationStore()
        accounts = InMemoryPaymentAccountStore({"Madina": 1000, "Otabek": 1000})
        decisions = InMemoryDecisionLog()
        coordinator = TwoPhaseCoordinator(decisions)

        def commit_both(res: Reservation, deposit: int, key: str | None, req_hash: str | None) -> None:
            coordinator.execute(
                f"tx-{res.id}",
                [accounts.participant(res.id, res.guest.name, deposit), store.participant(res, key, req_hash)],
            )

        service = BookingService(
            InMemoryRoomCatalog([R7, R8]),
            store,
            EmailSender(),
            slow_step_seconds=0.1,
            two_phase_commit=commit_both,
        )
        client = TestClient(create_app(service))

        def book(name: str, email: str) -> int:
            return client.post(
                "/reservations",
                json={
                    "guest_name": name,
                    "guest_email": email,
                    "room_number": "R7",
                    "check_in": "2026-11-12",
                    "check_out": "2026-11-14",
                },
            ).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(book, "Madina", "madina@example.com")
            f2 = pool.submit(book, "Otabek", "otabek@example.com")
            statuses = sorted([f1.result(), f2.result()])

        self.assertEqual(statuses, [201, 409])
        self.assertIn("COMMIT", decisions.decisions.values())
        self.assertIn("ABORT", decisions.decisions.values())
        self.assertEqual(accounts.balance_of("Madina") + accounts.balance_of("Otabek"), 1760)

    # 22 - P12b: 1-faza va 2-faza orasida qulash (stuck prepared) va qo'lda yakunlash
    def test_two_phase_crash_between_phases_leaves_prepared_pending(self):
        store = InMemoryReservationStore()
        accounts = InMemoryPaymentAccountStore({"Madina": 1000})
        decisions = InMemoryDecisionLog()
        coordinator = TwoPhaseCoordinator(decisions, fail_after_prepare=True)

        p_pay = accounts.participant("R101", "Madina", 240)
        p_res = store.participant(
            Reservation("R101", Guest("Madina", "madina@example.com"), R7, DateRange(date(2026, 11, 12), date(2026, 11, 14)))
        )

        with self.assertRaises(CoordinatorCrashError):
            coordinator.execute("tx-R101", [p_pay, p_res])

        # Ikkala ishtirokchi ham prepared holatda, lekin hech biri commit bo'lmagan
        self.assertTrue(accounts.has_prepared("tx-R101"))
        self.assertTrue(store.has_prepared("tx-R101"))
        self.assertIsNone(decisions.get("tx-R101"))
        self.assertEqual(store.count(), 0)
        self.assertEqual(accounts.balance_of("Madina"), 1000)

        # Qo'lda ROLLBACK PREPARED bilan tozalash
        p_pay.rollback_prepared("tx-R101")
        p_res.rollback_prepared("tx-R101")
        self.assertFalse(accounts.has_prepared("tx-R101"))
        self.assertFalse(store.has_prepared("tx-R101"))

    # 23 - P12c: Outbox + Relay + IdempotentEmailService xabarni yo'qotmaydi va dublikat yubormaydi
    def test_outbox_relay_and_idempotent_email_never_loses_or_duplicates(self):
        outbox = InMemoryOutboxStore()
        broker = InMemoryBroker()
        emails = IdempotentEmailService()
        relay = OutboxRelay(outbox, broker, emails)

        note = OutboxNote(note_id="note-R101", payload={"reservation_id": "R101", "guest_email": "m@e.com"})
        outbox.add(note)
        self.assertEqual(relay.relay_once(), 1)
        self.assertEqual(len(broker.read_all("notes")), 1)
        self.assertEqual(len(emails.sent_emails), 1)
        self.assertEqual(len(outbox.pending()), 0)

        # Xuddi shu note_id ikkinchi marta kelsa o'tkazib yuboriladi (skip)
        self.assertFalse(emails.handle(note))
        self.assertEqual(len(emails.sent_emails), 1)

    # 24 - P12c: Saga muvaffaqiyatli kartada Confirmed + Outbox yozadi
    def test_saga_confirms_and_writes_outbox_when_card_succeeds(self):
        store = InMemoryReservationStore()
        outbox = InMemoryOutboxStore()
        card = CardCompanyClient()
        saga = BookingSaga(InMemoryRoomCatalog([R7, R8]), store, outbox, card)

        res = saga.execute(Guest("Madina", "m@e.com"), R7, DateRange(date(2026, 11, 12), date(2026, 11, 14)))
        self.assertEqual(str(res), "Accepted R101")
        self.assertEqual(store.find("R101").status, ReservationStatus.CONFIRMED)
        self.assertEqual(card.charges["c-R101"], ("Madina", 240))
        self.assertEqual(len(outbox.pending()), 1)

    # 25 - P12c: Karta rad etilganda Saga Pending xonani darhol bo'shatadi
    def test_saga_releases_room_when_card_is_declined(self):
        store = InMemoryReservationStore()
        outbox = InMemoryOutboxStore()
        card = CardCompanyClient(declined_guests={"Madina"})
        saga = BookingSaga(InMemoryRoomCatalog([R7, R8]), store, outbox, card)

        res = saga.execute(Guest("Madina", "m@e.com"), R7, DateRange(date(2026, 11, 12), date(2026, 11, 14)))
        self.assertEqual(str(res), "PaymentFailed")
        self.assertEqual(store.find("R101").status, ReservationStatus.CANCELLED)
        self.assertFalse(store.has_overlap(R7, DateRange(date(2026, 11, 12), date(2026, 11, 14))))
        self.assertEqual(len(outbox.pending()), 0)

    # 26 - P12c: To'lovdan keyin qulash -> recover() va rad etilgan refund in-tray ga tushadi
    def test_saga_recovers_after_crash_and_sends_failed_refund_to_in_tray(self):
        room_out = Room("R7", "Standard", nightly_rate=100, in_service=True)
        catalog = InMemoryRoomCatalog([room_out])
        store = InMemoryReservationStore()
        outbox = InMemoryOutboxStore()
        card = CardCompanyClient(refuse_refunds=True)
        saga = BookingSaga(catalog, store, outbox, card, fail_after_charge=True)

        with self.assertRaises(SagaCrashError):
            saga.execute(Guest("Madina", "m@e.com"), room_out, DateRange(date(2026, 11, 12), date(2026, 11, 14)))

        # Endi R7 xizmatdan chiqariladi (ta'mirga), keyin recover() ishga tushiriladi
        catalog._by_number["R7"] = Room("R7", "Standard", nightly_rate=100, in_service=False)
        saga.fail_after_charge = False
        self.assertEqual(saga.recover(), 1)
        run = saga.runs["saga-R101"]
        self.assertTrue(run.needs_manual_review)
        self.assertEqual(run.status, "NEEDS_MANUAL_REVIEW")

    # 27 - P12c: Version vector: yangi (200), eski (409 StaleEdit), parallel (409 clash -> clashes)
    def test_version_vector_accepts_newer_refuses_stale_and_records_clash(self):
        store = InMemoryReservationStore()
        clashes = InMemoryClashStore()
        service = BookingService(InMemoryRoomCatalog([R7, R8]), store, EmailSender())
        client = TestClient(create_app(service, clash_store=clashes))

        created = client.post(
            "/reservations",
            json={
                "guest_name": "Madina",
                "guest_email": "madina@example.com",
                "room_number": "R7",
                "check_in": "2026-11-12",
                "check_out": "2026-11-14",
            },
        )
        res_id = created.json()["id"]

        # 1. Yangi tahrir (desk-1: 1) -> qabul qilinadi (200)
        ok = client.patch(f"/reservations/{res_id}/request", json={"special_request": "Kechki kirish", "vector": {"desk-1": 1}})
        self.assertEqual(ok.status_code, 200)

        # 2. Eski tahrir (desk-1: 0) -> rad etiladi (409 StaleEdit)
        stale = client.patch(f"/reservations/{res_id}/request", json={"special_request": "Eski", "vector": {"desk-1": 0}})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["detail"], "StaleEdit")

        # 3. Parallel tahrir (tablet-1: 1, desk-1: 0) -> Clash saqlanadi!
        clash = client.patch(f"/reservations/{res_id}/request", json={"special_request": "Ikki krovat", "vector": {"tablet-1": 1}})
        self.assertEqual(clash.status_code, 409)
        self.assertEqual(clash.json()["detail"], "ConcurrentEditClash")
        self.assertEqual(len(clashes.clashes), 1)


if __name__ == "__main__":
    unittest.main()
