# To'rtta biznes soha (context) - P05

## Words (mehmonxonaning so'zlari)

R1-R6 va koddan olingan so'zlar:

Room, Room type (Standard, Deluxe), Stay (DateRange), Check-in, Check-out, Night, Guest, Reservation, Reservation id (R101...), Confirmed, Cancelled, Accepted, Unavailable, InvalidDates, Free room, Deposit, Payment, Paid, Notification, Confirmation message, Email, SMS, Sent, Failed.

## Rooms (Xonalar)

**Vazifasi:** mehmonxonada qaysi xonalar borligini, ularning turi va narxini, xizmatda yoki ta'mirda ekanligini biladi.

- So'zlar: Room, Room type, Standard, Deluxe, nightly rate (kechasiga narx), in service / out of service
- Biladi: R7 (Standard), R8 (Deluxe), qaysi xona ta'mirda
- Bilmaydi: kim bron qilgan, kim to'lagan, qaysi xat ketgan

## Reservations (Bronlar)

**Vazifasi:** xonani ma'lum kechalarga bron qilish, bekor qilish va bronlarni ko'rsatish qoidalariga javob beradi.

- So'zlar: Reservation, Reservation id, Guest, Stay, Check-in, Check-out, Night, Confirmed, Cancelled, Accepted, Unavailable, InvalidDates, Free room
- Biladi: kim, qaysi xonani, qaysi sanalarga bron qilgan; bron holati
- Bilmaydi: xonaning narxi, to'lov qanday olinadi, xat qanday yuboriladi

## Payments (To'lovlar)

**Vazifasi:** depozit va to'lovlarni hisoblaydi va qabul qiladi (hozircha kodda yo'q, P06 da simulyatsiya qilinadi).

- So'zlar: Deposit, Payment, Paid, amount (summa), refund (qaytarish)
- Biladi: qancha depozit olinadi (masalan 30%), to'lov muvaffaqiyatli bo'ldimi
- Bilmaydi: xona bo'shmi, bron qoidalari, xat matni

## Notifications (Xabarnomalar)

**Vazifasi:** mehmonga tasdiq va boshqa xabarlarni yuboradi va yuborish xatolarini ushlaydi.

- So'zlar: Notification, Confirmation message, Email, SMS, Sent, Failed
- Biladi: kimga, nima, qaysi kanal orqali yuborish; yuborish muvaffaqiyatsiz bo'ldimi
- Bilmaydi: bron qoidalari yoki xona holati (faqat o'z xabar matnidagi ma'lumotni oladi)

## Same word, different meaning (bir xil so'z, har xil ma'no)

| So'z | Rooms | Reservations | Payments | Notifications |
|---|---|---|---|---|
| **Room** | haqiqiy xona: raqami, turi, narxi, xizmatdami | bron qilinadigan xona, faqat raqam orqali ko'rsatiladi | - | xabar matnidagi xona raqami |
| **Cancel** | - (xonani "xizmatdan chiqarish" boshqa narsa) | bron holati Confirmed -> Cancelled, kechalar bo'shaydi | depozitni qaytarish | bekor qilish xabarini yuborish |
| **Confirmed / Paid / Sent** | - | **Confirmed**: bron qabul qilingan | **Paid**: pul olingan | **Sent**: xabar jo'natilgan |
| **Free (bo'sh)** | xona xizmatda va ta'mirda emas | shu kechalarga Confirmed bron yo'q | - | - |

Muhim: Confirmed, Paid va Sent uchta alohida holat. Bron Confirmed bo'lib, hali Paid bo'lmasligi yoki xat Sent bo'lmasligi mumkin (R6).

## Rule owners (qoida egalari)

| # | Qoida | Egasi | Sababi |
|---|---|---|---|
| 1 | Kirish kuni kiradi, chiqish kuni kirmaydi; chiqish kirishdan keyin bo'lishi kerak (InvalidDates) | Reservations | Bu bron muddatining ma'nosi |
| 2 | **Bron qilish qoidasi:** bitta xona, bir kecha, ko'pi bilan bitta mehmon (Unavailable) | Reservations | Faqat Reservations kim qaysi kechaga bron qilganini biladi |
| 3 | Bronga id beriladi (R101, R102...), holati Confirmed | Reservations | Bronning o'z identifikatori |
| 4 | Faqat Confirmed bronni bekor qilish mumkin, kechalar bo'shaydi | Reservations | Bron holatining o'zgarishi |
| 5 | Ta'mirdagi xona (masalan R8) band qilinmaydi | Rooms | Xonaning holatini faqat Rooms biladi |
| 6 | Deluxe xona standartdan qimmat, narx kechasiga | Rooms | Narx xonaning xususiyati |
| 7 | Bron qilganda 30% depozit olinadi | Payments | Pul qoidalari bitta joyda bo'lishi kerak |
| 8 | Xat yuborilmasa ham bron yo'qolmaydi, xato qayd etiladi (R6) | Notifications | Yuborish xatosini jo'natuvchi o'zi ushlaydi, bronga tegmaydi |

## Between contexts (chegaradan nima o'tadi)

Strelkalar: Reservations -> Rooms, Reservations -> Payments, Reservations -> Notifications, Payments -> Notifications. Rooms va Notifications boshqa hech kimga bog'liq emas.

### Reservations -> Rooms (savol)
- **Savol:** "Bu xona mavjudmi va xizmatdami?"
- **So'rov maydonlari:** `room_number`
- **Javob maydonlari:** `exists`, `in_service`, `room_type`, `nightly_rate`

### Reservations -> Payments (savol)
- **Savol:** "Shu bron uchun depozit olinsinmi?"
- **So'rov maydonlari:** `reservation_id`, `guest_name`, `total_amount`
- **Javob maydonlari:** `paid` (ha/yo'q), `deposit_amount`

### Reservations -> Notifications (voqea)
- **Voqea:** `BookingConfirmed` (shuningdek `BookingCancelled`)
- **Maydonlar:** `reservation_id`, `guest_name`, `guest_email`, `room_number`, `check_in`, `check_out`
- Notifications butun Reservation sinfini olmaydi, faqat shu maydonlarni oladi (o'zining Confirmation message).

### Payments -> Notifications (voqea)
- **Voqea:** `DepositPaid`
- **Maydonlar:** `reservation_id`, `guest_email`, `amount`
