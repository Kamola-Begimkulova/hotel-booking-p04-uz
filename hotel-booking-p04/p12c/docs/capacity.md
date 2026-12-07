# Sig'im va yuklama bahosi (P07, 1-qadam)

## Taxminlar (Assumptions)
- Mehmonxonada 50 ta xona mavjud (hozircha `R7` va `R8`, keyinchalik 50 tagacha kengayadi).
- Pik yuklama: 1 daqiqada **200 ta mehmon** bo'sh xonalarni qidiradi (S1 / S5).
- O'qish / yozish nisbati: taxminan **50 : 1** (har 50 ta qidiruvga 1 ta bron to'g'ri keladi).
- Bitta bron qatori ma'lumotlar bazasida o'rtacha ~200 bayt joy egallaydi.

## 1. So'rovlar (Requests)
- **Pik qidiruv tezligi:** `200 so'rov / 60 soniya ≈ 3.3 req/s` (qisqa piklarda `~10 req/s`).
- **Bron qilish:** `~4 bron/daqiqa` (`< 0.1 req/s`).
- **Kunlik jami:** ~3 000–5 000 qidiruv va ~60–100 bron/kun.

## 2. Saqlash (Storage)
- `rooms` jadvali: 50–100 ta qator → **< 50 KB**.
- `reservations` jadvali: yiliga `100 × 365 = 36 500` qator → `36 500 × 200 bayt ≈ 7.3 MB/yil` (indekslar bilan **~20 MB/yil**).
- 5 yilda ham ma'lumotlar bazasi hajmi **< 150 MB** — bitta PostgreSQL instansiyasi uchun juda kichik.

## 3. Tarmoq o'tkazuvchanligi (Bandwidth)
- `GET /rooms/free` javobi: 2–20 ta xona uchun `~0.5–2 KB` JSON.
- Pikda: `10 req/s × 2 KB = 20 KB/s` (**~0.16 Mbps**) — oddiy tarmoq va bitta server uchun sezilarsiz yuklama.

## 4. Keyinchalik o'lchanadigan ko'rsatkichlar (What to measure later)
- `GET /rooms/free` p95 va p99 javob vaqti (maqsad: `< 100 ms`, S5 chegarasi `< 1 s`).
- PostgreSQL ulanishlar soni va so'rovlarning bajarilish rejasi (`EXPLAIN ANALYZE`).
- Bir vaqtda kelgan so'rovlardagi `409 Conflict` va ikki marta bron qilish holatlari (S1, `--race`).
