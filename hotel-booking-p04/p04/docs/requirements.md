# Mehmonxona bron qilish ilovasi - talablar (P03 + P04)

Asosiy qoida: bitta xona, bir kecha, ko'pi bilan bitta mehmon.
Yashash muddatiga kirish kuni kiradi, chiqish kuni kirmaydi (12-14 noyabr = 12 va 13 noyabr kechalari).

## R1 - Bo'sh xonalarni qidirish
Muddat (kirish, chiqish) berilganda, ilova shu muddat bilan kamida bitta tunni baham ko'radigan tasdiqlangan broni yo'q barcha xonalarni ko'rsatadi.
- Misol: 12-14 noyabr, hech narsa band emas -> R7, R8
- Tasdiq qatori: `Bo'sh xonalar 12-14 noy: R7, R8`

## R2 - Xona band qilish
Mehmon (veb-sayt orqali) yoki qabulxona xodimi to'g'ri muddatga bitta xonani bron qiladi. Bronga id beriladi (R101, R102, ...), holati Tasdiqlangan (Confirmed) bo'ladi va tasdiq xati yuboriladi.
- Misol: Madina R7 ni 12-14 noyabrga bron qiladi -> Accepted, id R101
- Tasdiq qatori: `Madina bron qiladi R7 12-14 noy: Accepted R101`

## R3 - To'qnashuv va noto'g'ri sanalarni rad etish
So'rov rad etiladi, agar xonada kamida bitta tunni baham ko'radigan Tasdiqlangan bron bo'lsa (Unavailable) yoki chiqish kuni kirish kunidan keyin bo'lmasa (InvalidDates). Boshqa bronning chiqish kunida boshlanadigan muddat to'qnashuv HISOBLANMAYDI.
- Misol: Otabek R7 ni 13-15 noyabrga so'raydi -> Unavailable
- Misol: Nilufar R7 ni 14-16 noyabrga so'raydi -> Accepted (Madinaning chiqish kunida boshlanadi)
- Misol: Otabek R8 ni 15-15 noyabrga so'raydi -> InvalidDates
- Tasdiq qatorlari: `Otabek bron qiladi R7 13-15 noy: Unavailable`, `Otabek bron qiladi R8 15-15 noy: InvalidDates`

## R4 - Bronni bekor qilish
Tasdiqlangan bronni bekor qilish holatini Bekor qilingan (Cancelled) ga o'zgartiradi va xonani o'sha kechalar uchun bo'shatadi. Noma'lum yoki allaqachon bekor qilingan bronni bekor qilib bo'lmaydi.
- Misol: Madina R101 ni bekor qiladi -> True, R7 12-14 noyabrga yana bo'sh
- Tasdiq qatori: `Madina bekor qiladi R101: True`

## R5 - Bronni ko'rish
Bron id si berilganda, qabulxona xodimi mehmon, xona, sanalar va holatni ko'radi.
- Misol: R101 -> Madina, R7, 12-14 noyabr, Confirmed

## R6 - Xabarnoma xatosi bronni yo'qotmaydi (P04, yangi)
Tasdiq xabarini yuborish muvaffaqiyatsiz bo'lsa ham, bron Confirmed holatida qoladi va natija Accepted bo'ladi. Xato yo'qolmaydi, qayd etiladi. Yangi xabar kanali (masalan, SMS) bron qilish qoidalariga tegmasdan qo'shiladi.
- Misol: pochta serveri ishlamayapti, Madina R7 ni 12-14 noyabrga bron qiladi -> Accepted R101, bron Confirmed
- Tasdiq: `test_failing_sender_never_loses_a_booking` o'tadi (python -m unittest -v)

## Hozircha yo'q narsalar
Bronlar faqat xotirada saqlanadi (qayta ishga tushirsa o'chadi). Ma'lumotlar bazasi, HTTP API, haqiqiy xatlar yo'q. Ikki so'rov bir vaqtda kelganda himoya yo'q (8-qadamga qarang).
