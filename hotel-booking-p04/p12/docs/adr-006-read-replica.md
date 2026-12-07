# ADR-006: Read-Replica va Read-Your-Writes marshrutlash

- **Holati:** Qabul qilingan (P12)
- **Sana:** 2026-12-07

## Kontekst

P11 gacha barcha o'qish va yozish so'rovlari bitta PostgreSQL serveriga borar edi. Qidiruvlar (kesh o'tkazib yuborganda) va bron sahifasi (`GET /reservations/{id}`) ko'payganda o'qishlar yozishlar bilan raqobatlashadi. Ikkinchi PostgreSQL (`db-replica`) qo'shilganda esa yangi muammo chiqadi: bron qilgan mehmon darhol sahifani yangilasa, asinxron replika hali yangilanmagani sababli `404` ko'rishi mumkin.

## Qaror

1. **Asinxron Read-Replica (`docker-compose.yml`):** `db` (Primary, 5432) -> `db-replica` (Replica, 5433) ga WAL orqali asinxron nusxalanadi.
2. **Qaysi o'qishlar bir lahza eski bo'lishi mumkin?**
   - Boshqa foydalanuvchilarning `GET /rooms/free` qidiruvlari (avval Redis 30s kesh, miss bo'lsa Replica).
   - Boshqa foydalanuvchilarning `GET /reservations/{id}` so'rovlari (Replica).
3. **Qaysi o'qishlar eski bo'lishi MUMKIN EMAS?**
   - Bron qilgan yoki bekor qilgan mehmonning **o'z so'rovlari** (`ReadYourWrites`): `POST /reservations` (`201`) va `DELETE /reservations/{id}` (`204`) javobida server `read_your_writes` cookie sini (`Max-Age = 5` soniya) beradi.
   - `RoutingReservationRepository` (`hotel_booking/read_routing.py`) ushbu 5 soniyalik oyna ichida o'sha mehmonning o'qishlarini (`GET /reservations/{id}`, `GET /rooms/free`) **Primary** ga yo'naltiradi; oyna tugagach o'qishlar yana **Replica** ga qaytadi.
4. **Yozishlar va bron tekshiruvi:** barcha yozishlar (`POST`, `DELETE`) har doim **Primary** da bajariladi.

## Oqibatlar

- **Ijobiy:** o'qish yuklamasi Replikaga ko'chadi, shu bilan birga bron qilgan mehmon hech qachon o'z bronini yo'qotib qo'ymaydi (`404` ko'rmaydi).
- **Oynaning narxi:** yozish qilgan har bir mijoz 5 soniya davomida Primary dan o'qiydi (odatda 1–2 ta refresh so'rovi — Primary uchun juda arzon). Agar replika lag 5 soniyadan oshsa, oyna qiymatini oshirish talab qilinadi.
