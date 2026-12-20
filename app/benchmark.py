"""Measure the effect of the Redis cache on the API.

Usage:
    python scripts/benchmark.py --base-url http://localhost:8080 --requests 200

It sends the same mix of requests twice: once with the cache bypassed by a unique
parameter (cold path, always hits Postgres) and once repeating identical requests
(warm path, served from Redis once populated). Reports p50/p95 for each.
"""
import argparse
import statistics
import time
import uuid

import httpx


ENDPOINTS = [
    "/api/v1/recipes/filters_metadata",
    "/api/v1/recipes/search?limit=10",
    "/api/v1/recipes/search?limit=10&cuisine_group=African",
    "/api/v1/recipes/search?limit=10&min_protein=20",
]


def timed_get(client: httpx.Client, url: str) -> float:
    start = time.perf_counter()
    resp = client.get(url)
    resp.raise_for_status()
    end = time.perf_counter()
    return (end - start) * 1000


def percentile(values, pct):
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(len(ordered) * pct / 100))
    return ordered[idx]


def run(base_url: str, n: int, bust_cache: bool) -> list:
    timings = []
    with httpx.Client(base_url=base_url, timeout=10) as client:
        for i in range(n):
            path = ENDPOINTS[i % len(ENDPOINTS)]
            if bust_cache:
                # A unique title makes every request a distinct cache key.
                sep = "&" if "?" in path else "?"
                path = f"{path}{sep}title={uuid.uuid4().hex[:8]}"
            timings.append(timed_get(client, path))
    return timings


def report(label: str, timings: list) -> None:
    print(
        f"{label:<22} n={len(timings):<4} "
        f"p50={statistics.median(timings):7.1f} ms  "
        f"p95={percentile(timings, 95):7.1f} ms  "
        f"mean={statistics.mean(timings):7.1f} ms"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--requests", type=int, default=200)
    args = parser.parse_args()

    # Warm the repeat set first so the "warm" run measures cache hits.
    run(args.base_url, len(ENDPOINTS), bust_cache=False)

    cold = run(args.base_url, args.requests, bust_cache=True)
    warm = run(args.base_url, args.requests, bust_cache=False)

    report("cache bypassed (DB)", cold)
    report("cache warm (Redis)", warm)

    speedup = statistics.median(cold) / max(statistics.median(warm), 0.001)
    print(f"\nMedian speed-up: {speedup:.1f}x")

    stats = httpx.get(f"{args.base_url}/health/cache").json()
    print(f"Cache stats: {stats}")


if __name__ == "__main__":
    main()