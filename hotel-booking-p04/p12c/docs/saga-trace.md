# Saga izi (P12c, 3–4-qadamlar)

## 3-qadam: 3 bosqichli bron sagasi (`Pending -> Charge -> Confirm`)
1. **HOLD:** bron `Pending` holatda saqlanadi (xona band qilinadi), `saga_runs` ga `HELD` yoziladi.
2. **CHARGE:** `CardCompanyClient` (`c-R101`, `240 EUR`) orqali karta yechiladi. Agar karta rad etilsa -> `Pending` bron `Cancelled` qilinadi va xona darhol bo'shaydi (`test_saga_releases_room_when_card_is_declined`).
3. **CONFIRM:** xona hali xizmatda bo'lsa, bron `Confirmed` bo'ladi va shu tranzaksiyada `outbox` ga xat yozuvi qo'shiladi (`test_saga_confirms_and_writes_outbox_when_card_succeeds`).

## 4-qadam: Qulashdan keyin tiklash va rad etilgan refund
- Agar ilova `CHARGE` dan keyin to'xtab qolsa (`fail_after_charge=True`), qayta ishga tushganda `BookingSaga.recover()` `CHARGED` holatidagi sagalarni yakunlaydi.
- Agar xona shu orada ta'mirga chiqib ketgan bo'lsa, saga `refund(c-R101)` yuboradi; agar karta kompaniyasi refundni ham rad etsa (`RefundRefusedError`), saga `NEEDS_MANUAL_REVIEW` (`in-tray`) holatiga tushadi (`test_saga_recovers_after_crash_and_sends_failed_refund_to_in_tray`).
