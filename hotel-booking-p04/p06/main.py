"""P06 - ishga tushirish va ulash (wiring) fayli.

Ilovada ichki (internal) sinflarni import qiladigan yagona fayl shu.
python main.py          -> oddiy demo
python main.py --race   -> ikki mehmon bir vaqtda bitta xonani bron qiladi
"""
from __future__ import annotations

import sys
import threading
import time
from datetime import date

from hotel_booking.notifications.internal import EmailSender
from hotel_booking.payments.internal import SimulatedPaymentGateway
from hotel_booking.reservations import BookingResult, BookingService, DateRange, Guest
from hotel_booking.reservations.internal import InMemoryReservationStore
from hotel_booking.rooms import Room
from hotel_booking.rooms.internal import InMemoryRoomCatalog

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
    # Endi har bir so'rov tekshirish bilan saqlash orasida yarim soniya kutadi.
    service = BookingService(rooms, store, EmailSender(), slow_step_seconds=0.5)
    stay = nov(12, 14)
    results: dict[str, BookingResult] = {}

    print("Madina va Otabek ikkalasi bir vaqtda R7 ni 12-14 noyabrga bron qilmoqda...")
    madina_request = threading.Thread(target=lambda: results.update(Madina=service.reserve(MADINA, R7, stay)))
    otabek_request = threading.Thread(target=lambda: results.update(Otabek=service.reserve(OTABEK, R7, stay)))
    madina_request.start()
    time.sleep(0.1)  # Otabek Madinadan sal keyin bosadi
    otabek_request.start()
    madina_request.join()
    otabek_request.join()

    print(f"Madina: {results['Madina']}")
    print(f"Otabek: {results['Otabek']}")
    confirmed = store.count_confirmed(R7, stay)
    print(f"R7 uchun 12-14 noyabrdagi tasdiqlangan bronlar: {confirmed}")
    print("Ikki marta bron qilindi! Ikkala so'rov ham saqlashdan oldin tekshirib bo'lgan edi."
          if confirmed > 1 else "R7 faqat bitta mehmonda.")


if __name__ == "__main__":
    run_race() if "--race" in sys.argv else run_demo()
