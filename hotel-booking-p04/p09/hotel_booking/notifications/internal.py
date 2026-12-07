"""Notifications modulining ichki kodi: Email, SMS va CompositeNotifier."""
from __future__ import annotations

from . import ConfirmationMessage, Notifier


# Simulyatsiya: hech narsa yubormaydi va tarmoq kerak emas.
class EmailSender:
    def __init__(self) -> None:
        self.sent = 0

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        self.sent += 1


# Simulyatsiya: SMS ham yubormaydi.
class SmsSender:
    def __init__(self) -> None:
        self.sent = 0

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        self.sent += 1


# R6: bir nechta jo'natuvchini birlashtiradi. Biri xato bersa, qolganlari ishlaydi va bron yo'qolmaydi.
class CompositeNotifier:
    def __init__(self, *senders: Notifier) -> None:
        self.senders = senders
        self.failures: list[Exception] = []

    def send_confirmation(self, message: ConfirmationMessage) -> None:
        for sender in self.senders:
            try:
                sender.send_confirmation(message)
            except Exception as error:  # xatoni yo'qotmaymiz, saqlab qo'yamiz
                self.failures.append(error)
