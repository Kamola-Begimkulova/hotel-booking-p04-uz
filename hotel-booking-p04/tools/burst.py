"""P10 burst vositasi: 30 ta ketma-ket bron so'rovini yuboradi va navbat hisoblagichlarini ko'rsatadi.

Ishga tushirish: python tools/burst.py
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
import time

import httpx


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5080")
    parser.add_argument("--count", type=int, default=30)
    args = parser.parse_args()

    start_day = date(2027, 1, 1)
    latencies_ms: list[float] = []
    accepted = 0

    with httpx.Client(timeout=10.0) as client:
        for i in range(args.count):
            check_in = start_day + timedelta(days=i)
            check_out = check_in + timedelta(days=1)
            payload = {
                "guest_name": f"Mehmon-{i + 1}",
                "guest_email": f"guest{i + 1}@example.com",
                "room_number": "R7",
                "check_in": check_in.isoformat(),
                "check_out": check_out.isoformat(),
            }
            t0 = time.perf_counter()
            res = client.post(f"{args.url}/reservations", json=payload)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            if res.status_code == 201:
                accepted += 1
        stats = client.get(f"{args.url}/stats").json()

    avg_ms = sum(latencies_ms) / len(latencies_ms)
    max_ms = max(latencies_ms)
    print(f"Yuborildi: {args.count}, Accepted (201): {accepted}")
    print(f"O'rtacha javob: {avg_ms:.2f} ms, Maksimal: {max_ms:.2f} ms")
    print(f"Notifications: {stats['notifications']}")


if __name__ == "__main__":
    main()
