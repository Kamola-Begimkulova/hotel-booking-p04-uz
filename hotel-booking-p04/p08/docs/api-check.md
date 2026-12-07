# API tekshiruvi: yettita so'rov (P07, 8-qadam)

Server: `http://localhost:5080` (`python main.py`)

| # | So'rov | Kutilgan HTTP holat va javob |
|---|---|---|
| 1 | `curl.exe -i "http://localhost:5080/openapi.yaml"` | `200 OK`, OpenAPI YAML shartnomasi |
| 2 | `curl.exe -i "http://localhost:5080/rooms/free?check_in=2026-11-12&check_out=2026-11-14"` | `200 OK`, `rooms: [R7, R8]`, `next_after: null` |
| 3 | `curl.exe -i -X POST -H "Content-Type: application/json" -d "@docs/requests/maya-r7.json" http://localhost:5080/reservations` | `201 Created`, `{"id":"R101","status":"Confirmed"}` |
| 4 | `curl.exe -i -X POST -H "Content-Type: application/json" -d "@docs/requests/omar-r7.json" http://localhost:5080/reservations` | `409 Conflict`, `{"detail":"Unavailable"}` |
| 5 | `curl.exe -i -X POST -H "Content-Type: application/json" -d "@docs/requests/omar-r8.json" http://localhost:5080/reservations` | `400 Bad Request`, `{"detail":"InvalidDates"}` |
| 6 | `curl.exe -i -X DELETE http://localhost:5080/reservations/R101` | `204 No Content` |
| 7 | `curl.exe -i -X DELETE http://localhost:5080/reservations/R101` | `404 Not Found` |

## Qayta ishga tushirish tekshiruvi (Restart check)
PostgreSQL (`docker compose up -d`) ishga tushirilgandan so'ng:
1. 3-so'rov (`maya-r7.json`) yuboriladi -> `201 Created` (`R101`).
2. `python main.py` to'xtatilib (`Ctrl+C`), qayta ishga tushiriladi.
3. 2-so'rov (`GET /rooms/free?check_in=2026-11-12&check_out=2026-11-14`) yuboriladi -> faqat `R8` qaytadi (`R7` hali ham band).
