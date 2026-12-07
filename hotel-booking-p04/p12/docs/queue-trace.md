# Xabarnoma navbati izi (Queue trace, P10)

## 1. Tajriba natijalari

| Rejim | 1 ta / 30 ta bron | O'rtacha HTTP javob | Maksimal | Queued | Rejected | Bronlar natijasi |
|---|---|---|---|---:|---:|---|
| **Sinxron `SlowEmailSender(1.0s)`** (1-qadam) | 1 ta bron | ~1000 ms | ~1005 ms | - | - | Mehmon xat serverini kutadi |
| **Cheksiz navbat (`max_queue_size=0`)** (3-qadam) | 30 ta burst | ~2 ms | ~9 ms | 30 | 0 | Hammasi xotirada to'planadi (OOM xavfi) |
| **Chegaralangan navbat (`max_queue_size=8`, `delay=0.2s`)** (5-qadam) | 30 ta burst (`tools/burst.py`) | **1.97 ms** | **8.87 ms** | **9** | **21** | **30/30 bron `201 Accepted`** |

## 2. Backpressure va Shutdown (5-6-qadamlar)
- Navbat to'lganda (`queue.Full`) `QueuedNotifier` yangi xabarni rad etadi (`rejected += 1`) va istisno ko'tarmaydi — shuning uchun bron qilish **hech qachon to'xtamaydi** (`201 Created`).
- Ilova to'xtatilganda (`Ctrl+C` / lifespan shutdown) `notifier.drain()` navbatdagi qolgan xabarlarni yuborib tugatguncha kutadi.
- **Cheklov:** agar jarayon `SIGKILL` / elektr uzilishi bilan to'satdan o'chsa, xotiradagi navbatdagi xabarlar yo'qoladi (bu P10 da ongli ravishda qabul qilingan, chunki bronning o'zi PostgreSQL da saqlangan).
