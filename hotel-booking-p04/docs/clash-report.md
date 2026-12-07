# Version Vector va to'qnashuvlar hisoboti (P12c, 5-qadam)

`PATCH /reservations/{id}/request` endpointida har bir mashina (`desk-1`, `tablet-1`) o'z hisoblagichini (`version_vector`) yuboradi:

1. **Yangi tahrir (`{"desk-1": 1}`):** joriy vektordan (`{}`) ustun (`dominates`) -> **`200 OK`** (`"Kechki kirish"` saqlandi).
2. **Eski tahrir (`{"desk-1": 0}`):** joriy vektor (`{"desk-1": 1}`) undan ustun -> **`409 Conflict` (`StaleEdit`)** bilan rad etildi.
3. **Parallel tahrir (`{"tablet-1": 1}`):** `desk-1: 1` bilan solishtirganda na biri, na ikkinchisi ustun (oflayn planshet mustaqil tahrir qilgan) -> **`409 Conflict` (`ConcurrentEditClash`)** qaytarildi va qabulxona xodimi hal qilishi uchun `clashes` jadvaliga saqlandi (`test_version_vector_accepts_newer_refuses_stale_and_records_clash`).
