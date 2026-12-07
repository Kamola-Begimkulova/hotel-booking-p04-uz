# ADR-004: Tasdiq xabarlarini fon navbati (Concurrency) orqali yuborish

- **Holati:** Qabul qilingan (P10)
- **Sana:** 2026-12-07

## Kontekst

P09 gacha `BookingService.reserve()` tasdiq xatini (`notifier.send_confirmation`) HTTP so'rov ichida sinxron yuborar edi. Pochta serveri 1 soniya kechiksa, bron qilish so'rovi ham 1 soniya kutib qolar, pochta serveri yiqilsa esa mehmonning kayfiyati buzilar edi.

## Qaror

**Chegaralangan jarayon ichidagi navbat + bitta fon worker (`Bounded Queue + Single Background Worker`):**

1. `QueuedNotifier` (`hotel_booking/notifications/internal.py`) `max_queue_size=8` o'lchamli `queue.Queue` va bitta fon thread (`daemon=True`) ishlatadi.
2. `BookingService.reserve()` xabarni `put_nowait()` bilan navbatga qo'yib, darhol `201 Created` qaytaradi (~2 ms).
3. Navbat to'lganda **backpressure** ishlaydi: yangi xabar tashlab yuboriladi (`rejected += 1`), lekin bron qilish muvaffaqiyatli qoladi (R6).
4. `GET /stats` 4 ta hisoblagichni (`queued`, `completed`, `rejected`, `in_flight`) e'lon qiladi.
5. Ilova to'xtaganda (`FastAPI lifespan shutdown`) `notifier.drain()` navbatdagi xabarlarni yuborib tugatadi.

## Rad etilgan 5 ta muqobil shakl

1. **Sinxron yuborish (request ichida):** so'rovni pochta serveriga bog'lab qo'yadi (~1000 ms).
2. **Har bir bron uchun yangi thread ochish:** katta burst da yuzlab thread ochilib xotira va CPU ni yeydi.
3. **Cheksiz navbat (`unbounded queue`):** sekin pochta serverida xotira to'lib (`OOM`) ilovani yiqitishi mumkin.
4. **`asyncio` fire-and-forget (`create_task`):** orqaga bosim (backpressure) va shutdown drain nazorati qiyinlashadi.
5. **Tashqi broker (RabbitMQ/Kafka) + alohida worker servis:** hozirgi bosqich uchun ortiqcha infratuzilma murakkabligi (P06 ADR-001 bilan bir xil tamoyil).

## Qabul qilingan yo'qotish

- Agar navbat to'lsa (`rejected > 0`) yoki jarayon kutilmaganda (`kill -9`) o'chsa, tasdiq xati yuborilmasligi mumkin; lekin asosiy ma'lumot — **bronning o'zi PostgreSQL da saqlangan**.
