"""P09 HTTP poyga vositasi: bir vaqtda ikkita POST /reservations so'rovini yuboradi.

Ishga tushirish: python tools/race_http.py
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor

import httpx


def send_booking(url: str, guest_name: str, guest_email: str) -> tuple[str, int, str]:
    payload = {
        "guest_name": guest_name,
        "guest_email": guest_email,
        "room_number": "R7",
        "check_in": "2026-11-12",
        "check_out": "2026-11-14",
    }
    res = httpx.post(f"{url}/reservations", json=payload, timeout=10.0)
    return guest_name, res.status_code, res.text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5080")
    args = parser.parse_args()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(send_booking, args.url, "Madina", "madina@example.com")
        f2 = pool.submit(send_booking, args.url, "Otabek", "otabek@example.com")
        results = [f1.result(), f2.result()]

    for name, status, body in results:
        print(f"{name}: HTTP {status} -> {body}")


if __name__ == "__main__":
    main()
