# Kesh tajribasi va o'lchovlar (P08)

`python tools/measure.py --count 1000` (`12–14 noyabr`, `2` ta xona: `R7`, `R8`) natijalari:

| Rejim | So'rovlar | O'rtacha (avg) | p95 | Cache hits | Cache misses | DB/ombor so'rovlari |
|---|---:|---:|---:|---:|---:|---:|
| **No cache** | 1000 | 1.25 ms | 1.83 ms | 0 | 0 | **3000** |
| **Cache-aside, TTL 30 s** | 1000 | 1.38 ms | 2.08 ms | **999** | **1** | **3** |

> Izoh: Xotira ombori (`USE_IN_MEMORY=1`) bilan o'lchanganda Python ichidagi kechikish kichik bo'lgani uchun HTTP vaqtlar yaqin chiqdi, lekin omborga tushgan so'rovlar soni **3000 tadan 3 taga** (**99.9%** ga) kamaydi. PostgreSQL + Docker muhitida har bir DB so'rovi tarmoq/disk kechikishini qo'shgani uchun vaqt farqi ham sezilarli bo'ladi.

## Stale result (Eski natija, 5-qadam)
Agar kesh faqat `TTL = 30 s` bilan ishlasa va `POST /reservations` keshni yangilamasa:
1. Mehmon `12–14 noyabr` ni qidiradi -> `R7, R8` keshga yoziladi.
2. Madina `R7` ni bron qiladi (`201 Created`).
3. Keyingi 30 soniya ichida qidiruv keshdan **hali ham `R7, R8`** ni ko'rsatadi (stale result).
4. Otabek `R7` ni bron qilmoqchi bo'lsa, `POST /reservations` **409 Conflict** qaytaradi, chunki bron qilish mantiqi keshni emas, to'g'ridan-to'g'ri PostgreSQL / omborni tekshiradi.

## Invalidatsiya (6-qadam)
Muvaffaqiyatli `POST /reservations` (`201`) va `DELETE /reservations/{id}` (`204`) so'rovlarida `availability:version` kaliti oshiriladi (`bump_version()`). Natijada oldingi versiyadagi barcha kesh kalitlari (`availability:v1:...`) darhol o'z kuchini yo'qotadi va keyingi qidiruv yangi holatni (`R8`) qaytaradi.

## Hot key va keyingi tor joy (7-qadam)
Agar barcha mehmonlar `31 dekabr – 2 yanvar` sanalarini qidirsa, barcha trafik bitta kesh kalitiga (`availability:v{N}:2026-12-31:2027-01-02`) tushadi (**hot key**): kesh `99.9%+` hit beradi, lekin tizimning keyingi tor joyi (`bottleneck`) endi qidiruvdan **`POST /reservations` va PostgreSQL yozish/qulflash** operatsiyasiga ko'chadi.
