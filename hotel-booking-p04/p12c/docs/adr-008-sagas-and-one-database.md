# ADR-008: Qaysi ishlar Saga, qaysilari bitta baza ichida qoladi

- **Holati:** Qabul qilingan (P12c)
- **Sana:** 2026-12-07

## Kontekst

P12b da ikkala baza ham mehmonxonaning o'z PostgreSQL serverlari edi, shuning uchun 2PC ishladi. Endi to'lov tashqi karta kompaniyasiga (`CardCompanyClient`) ko'chdi — tashqi kompaniya `PREPARE TRANSACTION` ni qo'llab-quvvatlamaydi. Shuningdek, tasdiq xati ham ilova o'chganda yo'qolmasligi kerak.

## Qaror

1. **Bitta baza ichida qoladigan ishlar (ACID tranzaksiya):**
   - `bronni tasdiqlash + outbox ga xat yozish` — bitta `hotel-db` tranzaksiyasida bajariladi (hech qachon xat yo'qolmaydi).
   - `bronni saqlash + idempotency_keys` (P11) va `no_overlapping_confirmed_bookings` (P09) — bitta `hotel-db` ichida qoladi.
2. **Saga bo'ladigan ishlar (tashqi tizim bilan):**
   - `bron + tashqi karta to'lovi`: `BookingSaga` (`Pending -> Charge -> Confirm + Outbox`). Karta rad etilsa yoki xona ta'mirga tushsa, kompensatsiya (`Cancelled` / `refund`) bajariladi; refund ham o'tmasa `saga_runs` da `NEEDS_MANUAL_REVIEW` (in-tray) ga yoziladi.
3. **Oflayn tahrirlar:** `VersionVector` + `clashes` jadvali yordamida parallel tahrirlar yo'qotilmaydi, qabulxonaga ko'rsatiladi.

## Oqibatlar

- Tashqi tizimlar bilan ishlaganda qulflar uzoq ushlab turilmaydi (2PC kerak emas).
- Kompensatsiya va `NEEDS_MANUAL_REVIEW` holatlari biznes jarayonining ochiq qismiga aylanadi.
