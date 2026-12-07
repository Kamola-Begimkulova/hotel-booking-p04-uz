# ADR-005: Idempotent bron qilish va jitterli qayta urinish

- **Holati:** Qabul qilingan (P11)
- **Sana:** 2026-12-07

## Kontekst

P10 gacha har bir `POST /reservations` yangi bron sifatida bajarilar edi. Agar mehmonning javobi tarmoqda yo'qolib qolsa va ilova/foydalanuvchi xuddi shu bronni qayta yuborsa (`retry`), P09 qoidasi uni `409 Unavailable` bilan rad etar edi — mehmon o'zining bron qilgan xonasi uchun "band" degan javob olar edi.

## Qaror

1. **`idempotency_keys` jadvali (`db/init.sql`):** `key TEXT PRIMARY KEY`, `request_hash TEXT NOT NULL`, `reservation_id TEXT REFERENCES reservations(id)`.
2. **Bitta tranzaksiyada kalitni band qilish:** `PostgresReservationStore.save_idempotent()` (va qulfli `InMemoryReservationStore.save_idempotent()`) bitta tranzaksiyada avval `idempotency_keys` ga kalitni yozadi, keyin bronni saqlaydi, keyin `reservation_id` ni bog'laydi.
3. **Takroriy so'rovga javob (`Idempotency-Key` headeri):**
   - Kalit allaqachon mavjud va `request_hash` **bir xil** bo'lsa -> qayta bron qilmasdan va xat yubormasdan birinchi javob (`201 Created`, `R101`) qaytariladi.
   - Kalit mavjud, lekin `request_hash` **boshqa** bo'lsa -> `422 Unprocessable Entity` (`IdempotencyKeyReused`).
4. **Mijoz qayta urinish yordamchisi (`hotel_booking/retry.py`):** `retry_with_jitter` exponential backoff + full jitter + qat'iy `deadline_seconds` bilan ishlaydi, shunda ko'plab mijozlar bir vaqtda qaytib serverni bosib qolmaydi (**retry storm** oldi olinadi).

## Oqibatlar

### Ijobiy
- Yo'qolgan javob tufayli qayta yuborilgan `POST /reservations` xavfsiz (`201` + bir xil `id`), dublikat bron yaratmaydi.
- Bir xil kalitni boshqa xona/sana bilan adashtirib ishlatish darhol `422` bilan ushlanadi.

### Narxi va qoplamaydigan holatlar
- Har bir idempotent bron uchun qo'shimcha `idempotency_keys` yozuvi saqlanadi (vaqt o'tishi bilan eski kalitlarni tozalash / TTL siyosati talab qilinishi mumkin).
- Agar mijoz umuman `Idempotency-Key` yubormasa, himoya ishlamaydi (orqaga moslik uchun ixtiyoriy qoldirilgan).
- `409 Conflict` yoki `400 Bad Request` javoblarini idempotency kaliti saqlab qolmaydi — faqat muvaffaqiyatli yaratilgan bronlar (`201`) bog'lanadi.
