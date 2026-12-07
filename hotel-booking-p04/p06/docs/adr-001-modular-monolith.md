# ADR-001: Modulli monolit arxitekturasi

- **Holati:** Qabul qilingan (P06)
- **Sana:** 2026-12-07

## Kontekst

P04 da `BookingService` interfeyslarga (`ReservationRepository`, `Notifier`) ajratildi, lekin barcha sinflar bitta paket ildizida (`hotel_booking/`) aralash turar edi. P05 da to'rtta biznes konteksti aniqlandi: **Rooms**, **Reservations**, **Payments** va **Notifications**. Agar kontekstlar o'z chegaralarini kod darajasida himoya qilmasa, vaqt o'tishi bilan `Reservations` to'g'ridan-to'g'ri `EmailSender` yoki `InMemoryRoomCatalog` kabi ichki sinflarga bog'lanib qolishi (S2 va S3 sifat stsenariylarini buzishi) mumkin.

Mikroservislarga o'tish esa hozircha ortiqcha: tarmoq kechikishi, taqsimlangan tranzaksiyalar va alohida deploy murakkabligi P06–P13 bosqichlari uchun foydasiz yuk bo'ladi.

## Qaror

Ilovani **bitta jarayonli modulli monolit** sifatida tuzamiz:

1. Har bir kontekst alohida paket sifatida ajratiladi:
   - `hotel_booking/rooms/` — public (`__init__.py`, `catalog.py`), internal (`internal.py`)
   - `hotel_booking/reservations/` — public (`__init__.py`, `booking.py`, `domain.py`), internal (`internal.py`)
   - `hotel_booking/payments/` — public (`__init__.py`), internal (`internal.py`)
   - `hotel_booking/notifications/` — public (`__init__.py`), internal (`internal.py`)
2. Modullar bir-biri bilan faqat `__init__.py` orqali eksport qilingan **ochiq shartnomalar (public contracts)** va DTO lar (`RoomInfo`, `PaymentRequest`, `PaymentResult`, `ConfirmationMessage`) orqali muloqot qiladi.
3. Hech bir modul boshqa modulning `internal.py` sini import qilmaydi; ilovada ichki sinflarni yig'ib bog'laydigan yagona joy — `main.py` (wiring).
4. Chegaralar `pyproject.toml` dagi `import-linter` arxitektura testlari bilan avtomatik tekshiriladi (`lint-imports`):
   - modullar `*.internal` ni import qila olmaydi;
   - `rooms`, `payments`, `notifications` modullari `reservations` ga bog'lanmaydi;
   - `rooms`, `payments`, `notifications` bir-biridan mustaqil.

## Oqibatlar

### Ijobiy
- `Payments` (S3) va yangi xabar kanallari (S2) boshqa modullarning ichki kodiga tegmasdan qo'shiladi.
- `lint-imports` buzilgan bog'liqlikni darhol qizil xato bilan ushlaydi (7-qadamda `reservations.booking -> notifications.internal` misolida tekshirildi).
- Bitta jarayon bo'lgani uchun testlar (`python -m unittest -v`) tarmoqsiz, 1 millisekund atrofida ishlaydi (S6).

### Salbiy / Cheklovlar
- Hozircha bitta xotirada ishlaydi, ma'lumotlar bazasi va bir vaqtdagi so'rovlar himoyasi (`--race`, S1) hali qo'shilmagan — bu keyingi bosqichlarda (`P07+`) hal qilinadi.
- Dasturchilar yangi import qo'shganda `lint-imports` ni ishga tushirishi shart, chunki Python tili `internal.py` ni texnik jihatdan yashirmaydi.
