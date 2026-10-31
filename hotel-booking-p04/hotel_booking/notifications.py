"""Xabarnomalar: BookingService faqat Notifier ni biladi, xat yoki SMS ni emas."""
from __future__ import annotations

from typing import Protocol

from .domain import Reservation


# Interfeys: bitta vazifa - bron tasdiqlanganini bildirish.
class Notifier(Protocol):
    def send_confirmation(self, reservation: Reservation) -> None: ...


# Simulyatsiya: hech narsa yubormaydi va tarmoq kerak emas.
class EmailSender:
    def __init__(self) -> None:
        self.sent = 0

    def send_confirmation(self, reservation: Reservation) -> None:
        self.sent += 1


# Simulyatsiya: SMS ham yubormaydi. BookingService'ga tegmasdan qo'shildi (7-qadam).
class SmsSender:
    def __init__(self) -> None:
        self.sent = 0

    def send_confirmation(self, reservation: Reservation) -> None:
        self.sent += 1


# R6: bir nechta jo'natuvchini birlashtiradi. Biri xato bersa, qolganlari ishlaydi va bron yo'qolmaydi.
class CompositeNotifier:
    def __init__(self, *senders: Notifier) -> None:
        self.senders = senders
        self.failures: list[Exception] = []

    def send_confirmation(self, reservation: Reservation) -> None:
        for sender in self.senders:
            try:
                sender.send_confirmation(reservation)
            except Exception as error:  # xatoni yo'qotmaymiz, saqlab qo'yamiz
                self.failures.append(error)
