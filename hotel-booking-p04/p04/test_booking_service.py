"""P04 testlari. Ishga tushirish: python -m unittest -v

1-6: P03 xulq-atvorini qulflaydi (refaktordan oldin ham, keyin ham o'tishi kerak).
7-8: 7-qadam - soxta jo'natuvchi (R6) va BookingService'ga tegmasdan SMS qo'shish.
"""
import unittest
from datetime import date

from hotel_booking.booking import BookingService
from hotel_booking.domain import DateRange, Guest, ReservationStatus, Room
from hotel_booking.notifications import CompositeNotifier, EmailSender, SmsSender
from hotel_booking.stores import InMemoryReservationStore

R7 = Room("R7", "Standard")
R8 = Room("R8", "Deluxe")
MADINA = Guest("Madina", "madina@example.com")
OTABEK = Guest("Otabek", "otabek@example.com")
NILUFAR = Guest("Nilufar", "nilufar@example.com")


def nov(check_in, check_out):
    return DateRange(date(2026, 11, check_in), date(2026, 11, check_out))


class FailingSender:
    """Soxta jo'natuvchi: har doim xato beradi."""

    def send_confirmation(self, reservation):
        raise RuntimeError("pochta serveri ishlamayapti")


class RecordingSender:
    """Soxta jo'natuvchi: qaysi bronlar haqida xabar berilganini eslab qoladi."""

    def __init__(self):
        self.reservations = []

    def send_confirmation(self, reservation):
        self.reservations.append(reservation)


class BookingServiceTests(unittest.TestCase):
    def setUp(self):
        self.store = InMemoryReservationStore()
        self.email = EmailSender()
        self.service = BookingService([R7, R8], self.store, self.email)

    # 1 - R1
    def test_all_rooms_free_when_nothing_booked(self):
        self.assertEqual(self.service.find_free_rooms(nov(12, 14)), [R7, R8])

    # 2 - R2
    def test_booking_is_accepted_and_emailed(self):
        result = self.service.reserve(MADINA, R7, nov(12, 14))
        self.assertEqual(str(result), "Accepted R101")
        self.assertEqual(self.email.sent, 1)

    # 3 - R3: kesishuvchi kechalar
    def test_overlapping_stay_is_unavailable(self):
        self.service.reserve(MADINA, R7, nov(12, 14))
        self.assertEqual(str(self.service.reserve(OTABEK, R7, nov(13, 15))), "Unavailable")
        self.assertEqual(self.email.sent, 1)

    # 4 - R3: chiqish kunida boshlanish to'qnashuv emas
    def test_stay_starting_on_checkout_day_is_accepted(self):
        self.service.reserve(MADINA, R7, nov(12, 14))
        self.assertEqual(str(self.service.reserve(NILUFAR, R7, nov(14, 16))), "Accepted R102")

    # 5 - R3: noto'g'ri sanalar
    def test_invalid_dates_are_rejected(self):
        self.assertEqual(str(self.service.reserve(OTABEK, R8, nov(15, 15))), "InvalidDates")
        self.assertEqual(self.store.count(), 0)

    # 6 - R4
    def test_cancel_frees_the_room(self):
        self.service.reserve(MADINA, R7, nov(12, 14))
        self.assertTrue(self.service.cancel("R101"))
        self.assertFalse(self.service.cancel("R101"))  # ikkinchi marta - False
        self.assertFalse(self.service.cancel("R999"))  # noma'lum id - False
        self.assertEqual(self.service.find_free_rooms(nov(12, 14)), [R7, R8])

    # 7 - R6: xato bergan jo'natuvchi bronni yo'qotmaydi
    def test_failing_sender_never_loses_a_booking(self):
        notifier = CompositeNotifier(FailingSender())
        service = BookingService([R7, R8], self.store, notifier)
        result = service.reserve(MADINA, R7, nov(12, 14))
        self.assertEqual(str(result), "Accepted R101")
        self.assertEqual(self.store.find("R101").status, ReservationStatus.CONFIRMED)
        self.assertEqual(len(notifier.failures), 1)

    # 8 - SMS BookingService'ga tegmasdan qo'shiladi
    def test_sms_is_added_without_touching_booking_service(self):
        sms, recorder = SmsSender(), RecordingSender()
        service = BookingService([R7, R8], self.store, CompositeNotifier(self.email, sms, recorder))
        service.reserve(MADINA, R7, nov(12, 14))
        self.assertEqual((self.email.sent, sms.sent), (1, 1))
        self.assertEqual(recorder.reservations[0].id, "R101")


if __name__ == "__main__":
    unittest.main()
