# ADR-007: Ikki baza o'rtasida Two-Phase Commit (2PC)

- **Holati:** Qabul qilingan (P12b)
- **Sana:** 2026-12-07

## Kontekst

P12 da bronlar `hotel_booking` bazasida saqlanar edi. P12b da mehmonlarning pullari va depozitlari (`120 EUR / kecha`) alohida `payments` PostgreSQL bazasiga (`5434`) ajratildi. Agar bron va to'lov ketma-ket alohida `COMMIT` qilinsa, o'rtada qulash bo'lganda xona band bo'lib, pul yechilmay qolishi (yoki aksincha) mumkin.

## Qaror

**Bron + depozit uchun Two-Phase Commit (`TwoPhaseCoordinator`):**
1. **1-faza (`PREPARE TRANSACTION`):** `payments-db` da balansdan depozit yechish va `hotel-db` da bron yozish tayyorlanadi (hali commit qilinmaydi). Agar birortasi rad etsa (`InsufficientFundsError` yoki `OverlapRejected`), `decisions` ga `ABORT` yozilib, ikkalasi ham `ROLLBACK PREPARED` qilinadi.
2. **Qaror jurnali (`decisions`):** ikkala ishtirokchi tayyor bo'lgandan so'ng `decisions` jadvaliga `COMMIT` yoziladi.
3. **2-faza (`COMMIT PREPARED`):** ikkala bazada ham tranzaksiya yakunlanadi.

## Narxi va cheklovlari

- **Narxi:** 1PC ga nisbatan ko'proq tarmoq va disk `fsync` xarajati (~30% lokalda, 2x–3x PostgreSQL da) hamda 1-faza va 2-faza orasida qulflar ushlab turilishi.
- **Nima qilmaydi:** 2PC faqat **bitta vaqtda qat'iy atomiklik** talab qiladigan `bron + depozit` uchun ishlatiladi; elektron pochta yuborish (`Notifications`, P10) yoki boshqa uzoq davom etadigan tashqi integratsiyalarda 2PC ishlatilmaydi (ular uchun navbat/outbox/saga afzal).
