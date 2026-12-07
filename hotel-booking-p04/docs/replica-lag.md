# Replika kechikishi (Replica lag) va to'xtash tahlili (P12)

## 1. Kechikishni o'lchash (2-qadam)
- **Tinch holatda (quiet):** `pg_stat_replication` dagi `replay_lag` ko'pincha `00:00:00` yoki `NULL` ko'rinadi, `sent_lsn == replay_lsn`.
- **Qaysi raqam aldaydi?** Replikada `now() - pg_last_xact_replay_timestamp()` tinch holatda **katta** (oxirgi yozishdan beri o'tgan vaqt!) bo'lib ko'rinadi, garchi replika 100% yetib olgan bo'lsa ham — ya'ni bu ko'rsatkich faqat yozishlar to'xtamaganda haqiqiy lagni bildiradi; haqiqiy o'lchov uchun primary dagi `pg_stat_replication` (`pg_wal_lsn_diff(sent_lsn, replay_lsn)`) va `replay_lag` ishlatiladi.
- **Yozish bursti ostida:** bir vaqtda ko'plab `INSERT` lar yuborilganda `replay_lag` bir necha o'n millisekundga ko'tariladi, shuning uchun darhol `GET /reservations/{id}` qilgan mehmon `404` ko'rishi mumkin (3-qadam: `test_get_reservation_reads_from_replica_when_no_cookie`).

## 2. Mashina to'xtaganda (5-qadam)
- **Asinxron replikatsiya (standart):** `db-replica` to'xtatilsa, **Primary yozishni davom ettiradi** (bron qilish `POST /reservations` ishlayveradi), lekin replika o'qishlari uziladi yoki vaqtinchalik xatolik beradi.
- **Sinxron replikatsiya (`synchronous_standby_names = '*'`):** `db-replica` to'xtatilsa, **har bir yozish (`POST /reservations`) javob bermay kutib qoladi** (availability yo'qoladi), chunki Primary replikadan tasdiq kutadi. Shuning uchun P12 da asinxron replikatsiya + 5 soniyalik `ReadYourWrites` oynasi tanlandi.
