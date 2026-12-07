# Sifat stsenariylari (P05, 1-qadam)

## Manfaatdor tomonlar (stakeholderlar)

| Kim | Nimaga e'tibor beradi |
|---|---|
| Mehmon (veb-sayt) | Xona haqiqatan band bo'lsin, tasdiq xati kelsin |
| Qabulxona xodimi | Bronni tez topsin, bekor qilsin, bir xonaga ikki mehmon tushmasin |
| Mehmonxona egasi | Daromad yo'qolmasin, yangi qoidalar (depozit, narx) tez qo'shilsin |
| Dasturchi | Kodni xavfsiz o'zgartirish, testlar tez va ishonchli |
| Texnik xodim (ekspluatatsiya) | Xat serveri yoki to'lov tizimi ishlamasa, ilova to'xtamasin |

## S1-S6

Har bir stsenariy: **manba -> qo'zg'atuvchi -> javob -> o'lchov**.

### S1 - To'g'rilik: ikki mehmon, bir xona
- **Manba:** Madina (veb-sayt) va Otabek (telefon)
- **Qo'zg'atuvchi:** ikkalasi bir vaqtda R7 ni 12-14 noyabrga bron qiladi
- **Javob:** bittasi Accepted, ikkinchisi Unavailable oladi
- **O'lchov:** bir vaqtda kelgan 100 ta so'rovdan bitta xona va bitta kecha uchun ko'pi bilan 1 ta Accepted
- **Holat:** hozir bajarilmaydi (`--race` demosi ikki marta bron qiladi), P07 da tuzatiladi

### S2 - O'zgartirish: yangi xabar kanali
- **Manba:** mehmonxona egasi
- **Qo'zg'atuvchi:** "Tasdiqni Telegram orqali ham yuboring"
- **Javob:** yangi jo'natuvchi sinf qo'shiladi
- **O'lchov:** 1 ta yangi sinf, bron qilish qoidalari faylida 0 ta qator o'zgaradi
- **Holat:** P04 da bajarilgan (SmsSender)

### S3 - O'zgartirish: depozit qoidasi
- **Manba:** mehmonxona egasi
- **Qo'zg'atuvchi:** "Bron qilganda 30% depozit olinsin"
- **Javob:** o'zgarish faqat Payments sohasida bajariladi
- **O'lchov:** Rooms va Notifications fayllarida 0 ta o'zgarish, jami 3 tadan kam fayl o'zgaradi
- **Holat:** hozir bajarilmaydi (BookingService ni o'zgartirish kerak bo'ladi)

### S4 - Chidamlilik: xat serveri ishlamayapti
- **Manba:** texnik xodim
- **Qo'zg'atuvchi:** pochta serveri javob bermaydi
- **Javob:** bron Confirmed qoladi, natija Accepted, xato qayd etiladi
- **O'lchov:** xat xatosi sababli yo'qolgan bronlar soni = 0
- **Holat:** P04 da bajarilgan (R6)

### S5 - Tezlik: bo'sh xonalarni qidirish
- **Manba:** mehmon
- **Qo'zg'atuvchi:** 50 ta xona va 1000 ta bron mavjud, mehmon sanalarni tanlaydi
- **Javob:** bo'sh xonalar ro'yxati ko'rsatiladi
- **O'lchov:** javob 1 soniyadan kam (kelishilgan taxminiy qiymat)
- **Holat:** hozircha o'lchanmagan

### S6 - Sinash mumkinligi: qoidani tekshirish
- **Manba:** dasturchi
- **Qo'zg'atuvchi:** bron qilish qoidasi o'zgartirildi
- **Javob:** testlar tarmoqsiz, haqiqiy xat yoki bazasiz ishlaydi
- **O'lchov:** hamma testlar 2 soniyadan kam vaqtda tugaydi, hech qanday tashqi tizim kerak emas
- **Holat:** bajarilgan (8 ta test, soxta jo'natuvchi bilan)
