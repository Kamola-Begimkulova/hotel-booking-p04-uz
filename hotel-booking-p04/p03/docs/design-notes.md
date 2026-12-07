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
