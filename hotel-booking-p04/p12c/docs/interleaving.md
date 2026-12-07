# Bir vaqtdagi so'rovlar aralashuvi (Interleaving) tahlili (P09)

## 1. Muammoning vaqt tartibidagi ko'rinishi (2-qadam)
Ikkita mehmon (`Madina` va `Otabek`) bir vaqtda `R7` ni `12–14 noyabr` ga bron qilganda (`HOTEL_SLOW_STEP=0.3`):

| Vaqt | So'rov A (Madina) | So'rov B (Otabek) | Baza / Ombor holati |
|---|---|---|---|
| `t1` | `has_overlap(R7, 12-14)` -> `False` | — | Bo'sh |
| `t2` | `sleep(0.3)` (tekshirish va saqlash orasida) | `has_overlap(R7, 12-14)` -> `False` | Hali bo'sh! |
| `t3` | `save(R101, Confirmed)` | `sleep(0.3)` | `R101` saqlandi |
| `t4` | `201 Created` qaytaradi | `save(R102, Confirmed)` -> **ikki marta bron!** | Ikkalasi ham tasdiqlandi! |

## 2. To'rtta tuzatish usuli va taqqoslash

### Usul 1: Ilova ichidagi qulf (`threading.Lock`, 3-qadam)
- `InMemoryReservationStore` ichida `threading.Lock` tekshirish va saqlashni bitta bo'linmas qadamga aylantiradi.
- **Natija:** bitta jarayonda (`python main.py --race`) ishlaydi, `confirmed = 1`.
- **Kamchilik (4-qadam):** ilovaning ikkita nusxasi (`HOTEL_PORT=5080` va `HOTEL_PORT=5081`) bitta bazaga ulanganda, har bir nusxaning o'z `Lock` i bo'ladi va double-booking qaytib keladi!

### Usul 2: Pessimistik qulf (`SELECT ... FOR UPDATE` guard row, 5-qadam)
- `rooms` jadvalidagi `R7` qatorini `SELECT * FROM rooms WHERE number = 'R7' FOR UPDATE` bilan qulflash.
- **Natija:** ikkinchi tranzaksiya birinchisi `COMMIT` qilguncha kutadi (bloklanadi).
- **Narxi:** kutish vaqti (latency) ortadi, barcha so'rovlar navbatga tiziladi va har bir dasturchi `FOR UPDATE` ni yozishni esdan chiqarmasligi kerak.

### Usul 3: Optimistik versiya (`version` ustuni, 6-qadam)
- `UPDATE rooms SET version = version + 1 WHERE number = 'R7' AND version = :old_version`.
- **Natija:** qulf yo'q, lekin ikkinchi so'rov `0 rows updated` olib, qayta urinishi (`retry`) yoki rad etilishi kerak.
- **Narxi:** qayta urinish mantiqi murakkab va baribir barcha kod yo'llari versiya tekshiruvini unutmasligi shart.

### Usul 4: PostgreSQL Exclusion Constraint (`EXCLUDE USING gist`, 7-qadam — TANLANGAN)
- `db/init.sql` da `btree_gist` yordamida bazaning o'ziga qoida o'rgatildi: bir xonada (`room_number WITH =`) kesishuvchi oraliq (`daterange(check_in, check_out, '[)') WITH &&`) faqat bitta `Confirmed` bron bo'lishi mumkin.
- **Natija:** PostgreSQL `23P01` (`ExclusionViolation`) xatosi beradi -> `PostgresReservationStore` uni `OverlapRejected` ga, `BookingService` `Unavailable` ga, API esa `409 Conflict` ga aylantiradi. Hech qanday kod yo'li, skript yoki ikkinchi server bu qoidani chetlab o'ta olmaydi.
