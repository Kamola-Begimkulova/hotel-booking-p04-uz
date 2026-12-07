# Outbox va Relay izi (P12c, 1–2-qadamlar)

## 1-qadam: P12b da yo'qolgan xat
P12b da tasdiq xati faqat xotiradagi `QueuedNotifier` navbatida turar edi. Agar bron commit qilingandan so'ng ilova to'satdan to'xtatilsa (`kill`), xotiradagi navbat ham, xat haqidagi yozuv ham yo'qoladi.

## 2-qadam: Transactional Outbox + Relay + Idempotent Email
1. Bron `Confirmed` bo'lishi bilan **bitta tranzaksiya** ichida `outbox` jadvaliga `note-R101` yoziladi.
2. `OutboxRelay` yuborilmagan yozuvlarni olib, **avval** `broker` (`redis:8`, `appendfsync always`, `stream: notes`) ga yuboradi, **keyin** `outbox` da `sent_at` ni belgilaydi (`at-least-once`).
3. `IdempotentEmailService` `emails` jadvalida `note_id` ni tekshiradi: xuddi shu xabar ikkinchi marta kelsa o'tkazib yuboradi (skip), shuning uchun mehmon faqat **bitta** tasdiq xati oladi (`test_outbox_relay_and_idempotent_email_never_loses_or_duplicates`).
