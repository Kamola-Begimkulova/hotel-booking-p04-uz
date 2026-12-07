"""Payments modulining ochiq shartnomasi (public contract)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PaymentRequest:
    reservation_id: str
    guest_name: str
    total_amount: int


@dataclass(frozen=True)
class PaymentResult:
    paid: bool
    deposit_amount: int


class PaymentGateway(Protocol):
    def charge_deposit(self, request: PaymentRequest) -> PaymentResult: ...


__all__ = ["PaymentRequest", "PaymentResult", "PaymentGateway"]
