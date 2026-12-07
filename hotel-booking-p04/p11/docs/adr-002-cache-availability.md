# ADR-002: Bo'sh xonalar qidiruvini Redis bilan keshlash

- **Holati:** Qabul qilingan (P08)
- **Sana:** 2026-12-07

## Kontekst

P07 da bo'sh xonalarni qidirish (`GET /rooms/free`) har safar ombor/PostgreSQL ga bir nechta so'rov yuborar edi (1000 ta qidiruv = 3000 ta DB so'rov). Pik yuklamada (1 daqiqada 200 ta mehmon) bir xil sanalar uchun aynan bir xil javob qayta-qayta hisoblanadi.

## Qaror

1. **PostgreSQL — yagona haqiqat manbai (`source of truth`):** barcha bron qilish (`POST /reservations`) va bekor qilish (`DELETE /reservations/{id}`) amallari faqat PostgreSQL ga tayanadi; bron qilish **hech qachon** keshni o'qimaydi.
2. **Cache-aside (`GET /rooms/free`):** kalit formati `availability:v{version}:{checkIn}:{checkOut}`, **TTL = 30 soniya**. Keshda topilsa (`hit`) darhol qaytariladi, topilmasa (`miss`) `BookingService.find_free_rooms` chaqirilib, natija 30 soniyaga keshga yoziladi.
3. **Invalidatsiya:** har bir muvaffaqiyatli `POST /reservations` (`201`) va `DELETE /reservations/{id}` (`204`) so'rovidan keyin `availability:version` qiymati oshiriladi (`bump_version()`). TTL=30s esa kutilmagan xato yoki tashqi o'zgarishlardan himoya (safety net) vazifasini bajaradi.

## Oqibatlar

### Ijobiy
- Takroriy qidiruvlarda DB so'rovlari 99%+ ga kamayadi (`3000 -> 3`).
- Bron qilish va bekor qilishdan keyin qidiruv natijasi darhol yangilanadi (stale holat bartaraf etiladi).
- Kesh ishlamay qolsa ham bron qilish to'g'riligi (`409 Conflict`) buzilmaydi.

### Salbiy / Cheklovlar
- `GET /rooms/free` da birinchi so'rov (yoki invalidatsiyadan keyingi birinchi so'rov) `cache miss` bo'ladi.
- Yuqori yozish yuklamasida (`POST`/`DELETE` juda ko'p bo'lsa) versiya tez-tez oshib, kesh samaradorligi pasayishi mumkin.
