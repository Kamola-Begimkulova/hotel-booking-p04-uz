"""P08 o'lchov vositasi: 1000 ta qidiruv so'rovini yuboradi va avg, p95, /stats ni chiqaradi.

Ishga tushirish: python tools/measure.py
"""
from __future__ import annotations

import argparse
import time

import httpx


def percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    index = min(len(sorted_values) - 1, int(len(sorted_values) * pct))
    return sorted_values[index]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5080")
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--check-in", default="2026-11-12")
    parser.add_argument("--check-out", default="2026-11-14")
    args = parser.parse_args()

    search_url = f"{args.url}/rooms/free?check_in={args.check_in}&check_out={args.check_out}"
    stats_url = f"{args.url}/stats"

    latencies_ms: list[float] = []
    with httpx.Client(timeout=10.0) as client:
        before = client.get(stats_url).json()
        for _ in range(args.count):
            t0 = time.perf_counter()
            res = client.get(search_url)
            res.raise_for_status()
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        after = client.get(stats_url).json()

    latencies_ms.sort()
    avg_ms = sum(latencies_ms) / len(latencies_ms)
    p95_ms = percentile(latencies_ms, 0.95)

    print(f"So'rovlar: {args.count}")
    print(f"O'rtacha (avg): {avg_ms:.2f} ms")
    print(f"p95:            {p95_ms:.2f} ms")
    print(f"Searches:       {after['searches'] - before['searches']}")
    print(f"Cache hits:     {after['cache_hits'] - before['cache_hits']}")
    print(f"Cache misses:   {after['cache_misses'] - before['cache_misses']}")
    print(f"DB queries:     {after['db_queries'] - before['db_queries']}")


if __name__ == "__main__":
    main()
