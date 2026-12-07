"""Payments modulining ichki kodi: simulyatsiya qilingan to'lov shlyuzi."""
from __future__ import annotations

from . import PaymentRequest, PaymentResult


class SimulatedPaymentGateway:
    def __init__(self, deposit_rate: float = 0.30, should_succeed: bool = True) -> None:
        self.deposit_rate = deposit_rate
        self.should_succeed = should_succeed
        self.charges: list[tuple[str, int]] = []

    def charge_deposit(self, request: PaymentRequest) -> PaymentResult:
        deposit = round(request.total_amount * self.deposit_rate)
        if not self.should_succeed:
            return PaymentResult(paid=False, deposit_amount=0)
        self.charges.append((request.reservation_id, deposit))
        return PaymentResult(paid=True, deposit_amount=deposit)
