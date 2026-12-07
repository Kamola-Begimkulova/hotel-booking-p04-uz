# ADR-003: Bir vaqtda bron qilishda double-booking ni bartaraf etish

- **Holati:** Qabul qilingan (P09)
- **Sana:** 2026-12-07

## Kontekst

P08 gacha `BookingService.reserve()` avval `has_overlap()` ni tekshirib, keyin `save()` qilar edi. Ikki parallel so'rov (yoki ikkita server nusxasi) bir vaqtda `has_overlap() == False` ko'rib, ikkalasi ham bir xonani bir kechaga bron qilib qo'yishi mumkin edi (S1 buzilishi).

## Qaror

**Qoidani ma'lumotlar bazasining o'ziga (`PostgreSQL EXCLUDE USING gist`) yuklaymiz:**

1. `db/init.sql` da `btree_gist` kengaytmasi va `no_overlapping_confirmed_bookings` cheklovi qo'shiladi (`room_number WITH =`, `daterange(check_in, check_out, '[)') WITH &&`, `WHERE (status = 'Confirmed')`).
2. Bron ID lari `count()` o'rniga `reservation_id_seq` (`next_reservation_id()`) orqali generatsiya qilinadi.
3. Bazadan kelgan `23P01` (`ExclusionViolation`) `OverlapRejected` istisnosiga, `BookingService` da `Unavailable` ga va HTTP API da `409 Conflict` ga aylantiriladi.
4. Xotira ombori (`InMemoryReservationStore`) ham testlar va mahalliy rejimda bir xil xulq-atvor berishi uchun `threading.Lock` ostida `OverlapRejected` ko'taradi.

## Rad etilgan muqobil yechimlar

1. **Ilova ichidagi qulf (`threading.Lock`):** faqat bitta jarayon ichida ishlaydi; ilova ikkita nusxada (`5080` va `5081`) ishga tushirilsa himoya yo'qoladi.
2. **Pessimistik qulf (`SELECT ... FOR UPDATE`):** bitta `rooms` qatorida navbat hosil qiladi va har bir yangi kod yo'lida qulf olishni unutish xavfi bor.
3. **Optimistik versiya (`version` ustuni):** har bir yangilashda qayta urinish (`retry`) kodini talab qiladi va boshqa SQL skript/servis uni chetlab o'tishi mumkin.

## Oqibatlar

- **Ijobiy:** qoida ma'lumotlar bazasi darajasida kafolatlanadi — nechta server nusxasi ishlashidan qat'i nazar bitta xona bir kechaga ikki marta sotilmaydi (S1).
- **Salbiy:** PostgreSQL `btree_gist` kengaytmasi va GiST indeksini saqlash uchun yozishda ozgina qo'shimcha xarajat bo'ladi (bizning yuklamada sezilarsiz).
