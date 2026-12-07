# Ikki fazali kommit narxi: 1PC vs 2PC (P12b, 4-qadam)

200 ta bron ketma-ket bajarilganda (xotira omborlari bilan lokal o'lchov):

| Usul | 200 ta bron vaqti | Qo'shimcha bosqichlar |
|---|---:|---|
| **1PC (bitta commit)** | **7.92 ms** | Oddiy saqlash |
| **2PC (`PREPARE` + `decisions` + `COMMIT PREPARED`)** | **10.31 ms** | Har bir bron uchun 2 ta tayyorlash + qaror yozish + 2 ta yakunlash (**~30% sekinroq** lokal xotirada; PostgreSQL disk `fsync` va tarmoqda 2x–3x sekinroq) |

> Izoh: PostgreSQL da har bir `PREPARE TRANSACTION` va `COMMIT PREPARED` alohida disk `fsync` va tarmoq round-trip talab qiladi, shuningdek `PREPARE` va `COMMIT PREPARED` orasida qulflar ushlab turiladi.
