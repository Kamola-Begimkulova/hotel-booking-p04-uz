"""Notifications modulining ochiq shartnomasi (public contract)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass(frozen=True)
class ConfirmationMessage:
    reservation_id: str
    guest_name: str
    guest_email: str
    room_number: str
    check_in: date
    check_out: date


class Notifier(Protocol):
    def send_confirmation(self, message: ConfirmationMessage) -> None: ...


__all__ = ["ConfirmationMessage", "Notifier"]
