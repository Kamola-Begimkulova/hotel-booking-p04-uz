# Ikki ma'lumotlar bazasi va Two-Phase Commit (P12b)

## 1. Ikki `psql` terminalida qo'lda 2PC (2-qadam)
- **Payments DB (`5434`):**
  ```sql
  BEGIN;
  UPDATE accounts SET balance = balance - 240 WHERE guest_name = 'Madina' AND balance >= 240;
  INSERT INTO payments (id, reservation_id, guest_name, amount, status) VALUES ('PAY-R101', 'R101', 'Madina', 240, 'Paid');
  PREPARE TRANSACTION 'tx-R101';
  ```
- **Hotel DB (`5432`):**
  ```sql
  BEGIN;
  INSERT INTO reservations (id, guest_name, guest_email, room_number, check_in, check_out, status)
  VALUES ('R101', 'Madina', 'madina@example.com', 'R7', '2026-11-12', '2026-11-14', 'Confirmed');
  PREPARE TRANSACTION 'tx-R101';
  ```
- Ikkalasi ham `PREPARE TRANSACTION` ga rozi bo'lgandan keyin `decisions` jadvaliga `COMMIT` yoziladi va ikkala bazada `COMMIT PREPARED 'tx-R101';` bajariladi.

## 2. Fazalar orasida qulash (5-qadam)
Agar koordinator 1-faza (`PREPARE TRANSACTION`) tugab, 2-faza (`COMMIT PREPARED`) boshlanishidan oldin to'xtab qolsa (`CoordinatorCrashError`):
- Ikkala bazada ham `SELECT * FROM pg_prepared_xacts;` da `tx-R101` osilib turadi.
- Ushbu qatorlarga tegishli qulflar (`locks`) ushlab turiladi — boshqa so'rovlar shu hisob yoki xona uchun kutib qoladi.
- Qoidani tiklash uchun `decisions` jadvali tekshiriladi: agar `COMMIT` yozilgan bo'lsa `COMMIT PREPARED 'tx-R101';`, aks holda `ROLLBACK PREPARED 'tx-R101';` qo'lda bajariladi (`test_two_phase_crash_between_phases_leaves_prepared_pending`).
