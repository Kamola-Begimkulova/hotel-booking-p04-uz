# Dizayn yozuvlari

## 1-qadam - Nega avval dizayn?
Madina (veb-sayt) va Otabek (telefon) elektron jadvalda R7 ni bo'sh deb ko'rishdi va ikkalasiga ham kesishuvchi kechalar uchun xona va'da qilindi. Kod yozishdan oldin qoidalarni chizib kelishib olsak, hamma bitta ro'yxat va "bo'sh" so'zining bitta ma'nosi bilan ishlaydi. Diagrammani o'zgartirish daqiqalar oladi, tayyor kodni o'zgartirish esa soatlar.

## 2-qadam - Talablar
Beshta qoida, R1-R5, har biri misol va tasdiq qatori bilan (requirements.md ga qarang). Eng muhimi R3: bitta xona, bir kecha, ko'pi bilan bitta mehmon.

## 3-qadam - Foydalanish holatlari
Aktyorlar: Mehmon (veb-sayt) va Qabulxona xodimi. Ikkalasi bir xil to'rtta holatdan foydalanadi: bo'sh xonalarni qidirish, xona band qilish, bronni bekor qilish, bronni ko'rish. Bitta umumiy tizim "13-kuni R7 bo'shmi?" savoliga bitta javob beradi.

## 4-qadam - Sinflar
- DateRange: check_in, check_out; is_valid(), overlaps(other)
- Guest: name, email
- Room: number, type
- Reservation: id, guest, room, stay, status; blocks(room, stay), cancel()
- ReservationStatus: Confirmed, Cancelled
- ReservationStore: save, find, has_overlap, count, count_confirmed
- EmailSender: send_confirmation
- BookingService: find_free_rooms, reserve, cancel
- BookingResult: outcome, reservation_id
Har bir sinfning bitta vazifasi bor. BookingService ishni muvofiqlashtiradi, qolganlari ma'lumot saqlaydi yoki bitta qoidani bajaradi.

## 5-qadam - Ketma-ketliklar
Bron qilish: chaqiruvchi -> BookingService.reserve -> sanalar to'g'rimi -> store.has_overlap -> Reservation yaratish -> store.save -> email.send_confirmation -> Accepted.
Bekor qilish: chaqiruvchi -> BookingService.cancel -> store.find -> reservation.cancel -> True/False.

## 6-qadam - Faoliyat
Qarorlar tartibi: sanalar to'g'rimi? -> xona bo'shmi? -> keyin yaratish, saqlash, xat yuborish. InvalidDates birinchi to'xtatadi, shuning uchun mantiqsiz so'rov omborga yetib bormaydi.

## 7-qadam - Kod
hotel_booking.py sinf diagrammasiga birma-bir mos keladi. `python hotel_booking.py` to'qqizta tasdiq qatorini chiqaradi (R1-R4 va 2 ta xat).

## 8-qadam - Musobaqa
Nima noto'g'ri ketdi: `python hotel_booking.py --race` Madina (R101) va Otabek (R102) ikkalasini ham R7 ga 12-14 noyabrga qabul qildi. Ikkala so'rov ham has_overlap ni birinchisi saqlashidan oldin bajardi, shuning uchun ikkalasi ham "bo'sh" ko'rdi (tekshirish va saqlash bitta bo'linmas qadam emas). Bu elektron jadval xatosining o'zi, endi dastur ichida. Haqiqiy yechim keyinroq: ma'lumotlar bazasi qoidani o'zi ta'minlashi kerak (qulf yoki unique/exclusion cheklov), shunda tekshirish va saqlash bitta qadam bo'ladi.

## 9-qadam - Tekshiruv ro'yxati
- [x] requirements.md da R1-R5 misol va tasdiq qatorlari bilan
- [x] diagrams.drawio da 5 sahifa
- [x] hotel_booking.py ishlaydi, natija tasdiq qatorlariga mos
- [x] design-notes.md da har bir qadamga javob bor


# P04 dizayn yozuvlari

## 1-qadam - Refaktoring nima?
Refaktoring - kodning ichki tuzilishini xulq-atvorni o'zgartirmasdan yaxshilash. Tashqaridan hamma narsa bir xil qoladi: bir xil kirish, bir xil natija. Faqat keyingi o'zgarishlar arzonlashadi. Yangi imkoniyat qo'shish refaktoring emas; ularni bir vaqtda aralashtirmaymiz.

## 2-qadam - Xulq-atvorni qulflash
Refaktordan oldin P03 koddan o'tgan 6 ta test yozildi: bo'sh xonalar (R1), bron qabul qilinishi va xat (R2), kesishuv, chiqish kunida boshlanish va noto'g'ri sanalar (R3), bekor qilish (R4). Ular "hech narsa buzilmadi" degan savolga tez javob beradi.

## 3-qadam - SOLID: bizning kod nimani buzadi
- S (bitta mas'uliyat): BookingService ham qoidalarni, ham id yaratishni, ham saqlash va xat yuborishni muvofiqlashtiradi. Hozircha chidasa bo'ladi, lekin ko'p narsani biladi.
- O (ochiq/yopiq): SMS qo'shish uchun reserve() ni ochib o'zgartirish kerak edi. Kengaytirish o'zgartirishni talab qildi. Buzilgan.
- L (almashtirish): P03 da almashtiradigan hech narsa yo'q edi, shuning uchun hali buzilmagan, lekin tekshirib bo'lmaydi.
- I (kichik interfeys): interfeys umuman yo'q. Interfeyslar yaratilganda ularni kichik saqlaymiz (Notifier - bitta metod).
- D (bog'liqlikni teskari qilish): BookingService aniq ReservationStore va EmailSender sinflariga bog'langan. Bu eng katta muammo: PostgreSQL (P07) yoki SMS kelganda BookingService ochiladi, va xatoni isbotlab bo'lmaydi, chunki test doim haqiqiy EmailSender orqali o'tadi. Buzilgan.

## 4-qadam - Maqsad dizayni
"Classes - after" sahifasi (diagrams.drawio). BookingService endi ikkita interfeysga tayanadi: ReservationRepository (InMemoryReservationStore uni bajaradi) va Notifier (EmailSender, SmsSender, CompositeNotifier bajaradi). Domen sinflari (DateRange, Guest, Room, Reservation, BookingResult) hech narsaga bog'liq emas.

## 5-qadam - Refaktor
Kichik qadamlar, har birida testlar yashil:
1. Fayllarga ajratish: domain.py, stores.py, notifications.py, booking.py, main.py.
2. ReservationStore nomini InMemoryReservationStore ga o'zgartirish va ReservationRepository interfeysini qo'shish.
3. EmailSender uchun Notifier interfeysini qo'shish.
4. BookingService konstruktorini interfeyslarga o'tkazish (maydon nomi email -> notifier).
Mantiq (reserve, cancel, find_free_rooms) bir qatorga ham o'zgarmadi.

## 6-qadam - Hech narsa o'zgarmaganini isbotlash
- `python main.py` P03 bilan bir xil to'qqiz qatorni chiqaradi (qatorma-qator solishtirildi).
- `python main.py --race` ham bir xil: "Ikki marta bron qilish!" hali ham chiqadi. Poyga xatosi refaktor bilan tuzalmaydi va tuzalmasligi kerak, chunki u keyingi darslar mavzusi.
- `python -m unittest -v`: 6 ta test refaktordan keyin ham o'tadi.

## 7-qadam - Foydasini his etish
- Soxta jo'natuvchi (FailingSender) bilan R6 ni isbotladik: xat xato bersa ham bron Confirmed qoladi (CompositeNotifier xatoni qayd etadi).
- SMS qo'shish uchun faqat SmsSender yozildi va CompositeNotifier ga berildi. booking.py ga tegilmadi.
- Natija: 8 ta yashil test, R6 requirements.md da.

## 8-qadam - Tekshiruv ro'yxati
- [x] P03 demo va --race ishlaydi, natija o'zgarmagan
- [x] hotel_booking/ paketi: __init__, booking, domain, notifications, stores; main.py
- [x] test_booking_service.py da 8 ta test yashil
- [x] requirements.md da R1-R6
- [x] diagrams.drawio da P03 sahifalari va "Classes - after"
- [x] design-notes.md da P03 javoblari va P04 bo'limlari




# P06 design notes

## 1-qadam - Xulq-atvorni qulflash
P04 dagi 8 ta test (`python -m unittest -v`), 9 qatorli demo (`python main.py`) va `--race` (`python main.py --race`) ishga tushirildi — hammasi P04 bilan bir xil natija berdi.

## 2-4-qadamlar - To'rtta modul va shartnomalar
`docs/contexts.md` asosida to'rtta modul ajratildi:
- `rooms`: `Room`, `RoomInfo`, `RoomCatalog` (public); `InMemoryRoomCatalog` (`internal.py`).
- `notifications`: `ConfirmationMessage`, `Notifier` (public); `EmailSender`, `SmsSender`, `CompositeNotifier` (`internal.py`). `Reservation` sinfi o'rniga faqat `ConfirmationMessage` DTO ishlatiladi.
- `payments`: `PaymentRequest`, `PaymentResult`, `PaymentGateway` (public); `SimulatedPaymentGateway` (`internal.py`, 30% depozit).
- `reservations`: `BookingService`, `BookingResult`, `DateRange`, `Guest`, `Reservation`, `ReservationRepository`, `ReservationStatus` (public); `InMemoryReservationStore` (`internal.py`).

## 5-qadam - Ulash (Wiring)
Ilovada `*.internal` modullarini import qiladigan yagona fayl — `main.py` (hamda testlar uchun `test_booking_service.py`).

## 6-7-qadamlar - Arxitektura testlari va ataylab buzish
`pyproject.toml` da `import-linter` uchun 3 ta chegara kontrakti yozildi (`No module imports internal code`, `Supporting modules do not depend on Reservations`, `Rooms, Payments, and Notifications are independent`).
7-qadamda `reservations/booking.py` ga vaqtincha `from hotel_booking.notifications.internal import EmailSender` qo'shilganda `lint-imports` `Contracts: 2 kept, 1 broken` bilan xato berdi (`hotel_booking.reservations.booking -> hotel_booking.notifications.internal (l.7)`). Olib tashlangandan keyin `Contracts: 3 kept, 0 broken` holatiga qaytdi.

## 8-qadam - Tekshiruv ro'yxati
- [x] `python -m unittest -v` — 8 ta test yashil
- [x] `python main.py` — P04 bilan bir xil 9 qator
- [x] `python main.py --race` — musobaqa xatosi hali mavjud (`2` ta tasdiqlangan bron)
- [x] `lint-imports` — 3 ta kontrakt o'tadi (`3 kept, 0 broken`)
- [x] `docs/adr-001-modular-monolith.md` yozildi
- [x] `docs/diagrams.drawio` ga `"Modules"` sahifasi qo'shildi


# P07 design notes

## 1-qadam - Sig'im bahosi
`docs/capacity.md` da yuklama, saqlash hajmi va tarmoq o'tkazuvchanligi hisoblandi (pikda ~3.3–10 req/s, yiliga ~20 MB DB hajmi, ~20 KB/s tarmoq).

## 2-3-qadamlar - PostgreSQL va OpenAPI shartnomasi
- `docker-compose.yml` (PostgreSQL 18) va `db/init.sql` (`rooms`, `reservations` jadvallari hamda `R7`, `R8` boshlang'ich ma'lumotlari) yozildi.
- `docs/openapi.yaml` da `/rooms/free`, `/reservations`, `/reservations/{reservation_id}` endpointlari va status kodlari (`200`, `201`, `204`, `400`, `404`, `409`) tavsiflandi.

## 4-6-qadamlar - FastAPI veb-ilova va API testlari
- `hotel_booking/api.py` to'rtta moduldan tashqarida yaratildi va faqat `BookingService` public kontraktiga tayanadi (`pyproject.toml` da ham tekshirildi).
- `test_api.py` da `TestClient` orqali 4 ta API testi qo'shildi (`200` + `limit`/`after` sahifalash, `201` -> `409`, `400`, `204` -> `404`).

## 7-8-qadamlar - PostgreSQL omborlari va ulash
- `PostgresRoomCatalog` (`rooms/internal.py`) va `PostgresReservationStore` (`reservations/internal.py`) qo'shildi.
- `Reservation.blocks` xona raqami (`room.number`) bo'yicha tekshirishga o'tkazildi va `BookingService.cancel` bekor qilingan holatni `store.save(reservation)` orqali bazaga yozadi.
- `main.py` endi `http://127.0.0.1:5080` da FastAPI serverini ishga tushiradi (`--demo` va `--race` rejimlari saqlangan).
- Natija: `python -m unittest -v` (12 ta test: 8 ta domen + 4 ta API) o'tdi, `lint-imports` (`3 kept, 0 broken`) o'tdi. (Eslatma: joriy kompyuterda Docker Desktop o'rnatilmagani uchun PostgreSQL konteyneri mahalliy ishga tushirilmadi; Docker Desktop yoqilgan muhitda `docker compose up -d` bilan to'g'ridan-to'g'ri ishlaydi).


# P08 design notes

## 1-4-qadamlar - O'lchov, Redis va Cache-aside
- `hotel_booking/api_cache.py` da `AvailabilityCache` (`RedisAvailabilityCache` va testlar uchun `InMemoryAvailabilityCache`) yaratildi: kalit `availability:v{version}:{checkIn}:{checkOut}`, `TTL = 30 s`.
- `hotel_booking/api.py` ga `GET /stats` (`searches`, `cache_hits`, `cache_misses`, `db_queries`) va `GET /rooms/free` uchun cache-aside qo'shildi.
- `tools/measure.py` orqali 1000 ta qidiruv o'lchandi: keshsiz `3000` DB so'rov (`avg 1.25 ms`, `p95 1.83 ms`), kesh bilan `3` DB so'rov (`999` hit, `1` miss).

## 5-8-qadamlar - Invalidatsiya, testlar va ADR-002
- Muvaffaqiyatli `POST /reservations` (`201`) va `DELETE /reservations/{id}` (`204`) `availability:version` ni oshiradi (`bump_version()`).
- `test_api.py` ga 2 ta kesh testi qo'shildi (jami 14 ta test: `OK`).
- `docs/cache-experiment.md` va `docs/adr-002-cache-availability.md` yozildi.


# P09 design notes

## 1-7-qadamlar - Poyga, qulflar va Exclusion Constraint
- `db/init.sql` ga `btree_gist`, `reservation_id_seq` va `no_overlapping_confirmed_bookings` (`EXCLUDE USING gist`) qo'shildi.
- `OverlapRejected` istisnosi va `ReservationRepository.next_reservation_id()` qo'shildi (`BookingService` rad etilgan saqlashni `Unavailable` -> `409 Conflict` ga aylantiradi).
- `InMemoryReservationStore` ichida `threading.Lock` ostida tekshirish va `OverlapRejected` qo'shildi (`python main.py --race` endi `1` ta tasdiqlangan bron qoldiradi).
- `PostgresReservationStore` `23P01` (`ExclusionViolation`) ni `OverlapRejected` ga o'giradi.
- `tools/race_http.py` va `main.py` (`HOTEL_SLOW_STEP`, `HOTEL_PORT`) qo'shildi: parallel so'rovlarda bittasi `201 Created`, ikkinchisi `409 Conflict` oladi.

## 8-qadam - Tekshiruv va hujjatlar
- `test_api.py` ga 2 ta concurrency testi qo'shildi (jami 16 ta test: `OK`).
- `lint-imports`: `Contracts: 3 kept, 0 broken.`
- `docs/interleaving.md` va `docs/adr-003-booking-concurrency.md` yozildi.


# P10 design notes

## 1-6-qadamlar - Sekin jo'natuvchi, chegaralangan navbat va Shutdown drain
- `notifications/__init__.py` ga `NotificationCounts` (`queued`, `completed`, `rejected`, `in_flight`) qo'shildi.
- `notifications/internal.py` ga `SlowEmailSender` va `QueuedNotifier(max_queue_size=8)` qo'shildi.
- `api.py` va `openapi.yaml` dagi `GET /stats` ga `notifications` hisoblagichlari qo'shildi; `FastAPI lifespan` shutdown da `notifier.drain()` chaqiriladi.
- `tools/burst.py` bilan 30 ta bron yuborilganda (`HOTEL_EMAIL_DELAY=0.2`, `HOTEL_QUEUE_SIZE=8`): `30/30` bron `201 Accepted` (`avg 1.97 ms`), `queued=9`, `rejected=21`.

## 7-8-qadamlar - Testlar va ADR-004
- `test_api.py` ga 3 ta queue testi qo'shildi (jami 19 ta test: `OK`).
- `lint-imports`: `Contracts: 3 kept, 0 broken.`
- `docs/queue-trace.md` va `docs/adr-004-notification-concurrency.md` yozildi.


# P11 design notes

## 1-5-qadamlar - Idempotency jadvali, hash va bitta tranzaksiya
- `db/init.sql` ga `idempotency_keys` jadvali qo'shildi (`key` PK, `request_hash`, `reservation_id`).
- `reservations/domain.py` va `booking.py` ga `IdempotencyConflict`, `compute_request_hash()` va `save_idempotent()` qo'shildi.
- `api.py` da `Idempotency-Key` headeri qabul qilinadi: takroriy bir xil so'rovda birinchi `201` + `id` qaytadi, boshqa tarkibli so'rovda `422` qaytadi.

## 6-7-qadamlar - Jitterli retry, testlar va ADR-005
- `hotel_booking/retry.py` da `retry_with_jitter()` (exponential backoff + full jitter + deadline) yozildi.
- `test_api.py` ga 3 ta P11 testi qo'shildi (jami 22 ta test: `OK`).
- `lint-imports`: `Contracts: 3 kept, 0 broken.`
- `docs/adr-005-idempotent-booking.md` yozildi.


# P12 design notes

## 1-4-qadamlar - PostgreSQL Replica, GET /reservations/{id} va ReadYourWrites
- `docker-compose.yml` ga `db-replica` (`5433`), `db/pg_hba.conf` va `db/init.sql` ga `replicator` roli qo'shildi.
- `BookingService.get_reservation()` va `GET /reservations/{reservation_id}` endpointi qo'shildi (`openapi.yaml` yangilandi).
- `hotel_booking/read_routing.py` (`RoutingReservationRepository`) yaratildi: yozishlar Primary ga, o'qishlar Replica ga, lekin `read_your_writes` cookie (`5` soniya) bor mijozning o'qishlari Primary ga yo'naltiriladi.

## 5-6-qadamlar - Testlar, lag tahlili va ADR-006
- `test_api.py` ga 4 ta P12 testi qo'shildi (jami 26 ta test: `OK`).
- `lint-imports`: `Contracts: 3 kept, 0 broken.`
- `docs/replica-lag.md` va `docs/adr-006-read-replica.md` yozildi.


# P12b design notes

## 1-3-qadamlar - Payments bazasi va 2PC koordinator
- `db/payments.sql` (`accounts`, `payments`), `db/init.sql` (`decisions`) va `docker-compose.yml` (`payments-db` port `5434`, `max_prepared_transactions=64`) qo'shildi.
- `hotel_booking/two_phase.py` (`TwoPhaseCoordinator`, `PostgresDecisionLog`, `InMemoryDecisionLog`) yaratildi.
- `payments/internal.py` (`InMemoryPaymentAccountStore`, `PostgresTwoPhasePaymentParticipant`) va `reservations/internal.py` (`participant`) 2PC ga moslandi.
- `BookingService` va `main.py` 2PC koordinatoriga ulandi (`120 EUR / kecha` depozit); `api.py` `PaymentFailed` uchun `402` qaytaradi.

## 4-6-qadamlar - O'lchov, testlar va ADR-007
- `test_api.py` ga 4 ta 2PC testi qo'shildi (jami 30 ta test: `OK`).
- `lint-imports`: `Contracts: 3 kept, 0 broken.`
- `docs/two-databases.md`, `docs/two-phase-cost.md` va `docs/adr-007-two-phase-commit.md` yozildi.


# P12c design notes

## 1-2-qadamlar - Broker, Transactional Outbox va Idempotent Email
- `docker-compose.yml` ga `broker` (`redis:8`, `appendfsync always`, port `6380`) qo'shildi.
- `db/init.sql` ga `outbox`, `emails`, `saga_runs`, `clashes` jadvallari va `reservations.status` ga `Pending` holati qo'shildi.
- `hotel_booking/notifications/outbox.py` da `OutboxStore`, `MessageBroker`, `OutboxRelay` va `IdempotentEmailService` yozildi.

## 3-6-qadamlar - BookingSaga, VersionVector, testlar va ADR-008
- `hotel_booking/saga.py` da 3 bosqichli `BookingSaga` (`HOLD -> CHARGE -> CONFIRM + Outbox`), `CardCompanyClient` va `recover()` yozildi.
- `hotel_booking/version_vector.py` da `VersionVector`, `ClashRecord` va `api.py` da `PATCH /reservations/{id}/request` qo'shildi.
- `test_api.py` ga 5 ta P12c testi qo'shildi (jami 35 ta test: `OK`, `lint-imports`: `3 kept, 0 broken`).
- `docs/outbox-trace.md`, `docs/saga-trace.md`, `docs/clash-report.md` va `docs/adr-008-sagas-and-one-database.md` yozildi.