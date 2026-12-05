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