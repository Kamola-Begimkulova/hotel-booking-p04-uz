"""P07 + P08 API testlari (FastAPI TestClient orqali). Ishga tushirish: python -m unittest -v"""
import unittest

from fastapi.testclient import TestClient

from hotel_booking.api import create_app
from hotel_booking.api_cache import InMemoryAvailabilityCache
from hotel_booking.notifications.internal import EmailSender
from hotel_booking.payments.internal import SimulatedPaymentGateway
from hotel_booking.reservations import BookingService
from hotel_booking.reservations.internal import InMemoryReservationStore
from hotel_booking.rooms import Room
from hotel_booking.rooms.internal import InMemoryRoomCatalog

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


if __name__ == "__main__":
    unittest.main()
