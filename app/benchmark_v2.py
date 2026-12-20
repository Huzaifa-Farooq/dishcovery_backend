"""Measure the effect of the Redis cache on the API under sequential or concurrent load.

Usage:
    python scripts/benchmark.py --base-url http://localhost:8000 --requests 200 --concurrency 10
"""

import argparse
import asyncio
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


async def timed_get(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    url: str,
) -> float:
    async with semaphore:
        start = time.perf_counter()
        resp = await client.get(url)
        resp.raise_for_status()
        end = time.perf_counter()
        return (end - start) * 1000


def percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(len(ordered) * pct / 100))
    return ordered[idx]


def build_paths(n: int, bust_cache: bool) -> list[str]:
    paths = []
    for i in range(n):
        path = ENDPOINTS[i % len(ENDPOINTS)]
        if bust_cache:
            # A unique title makes every request a distinct cache key.
            sep = "&" if "?" in path else "?"
            path = f"{path}{sep}title={uuid.uuid4().hex[:8]}"
        paths.append(path)
    return paths


async def run(
    base_url: str,
    n: int,
    bust_cache: bool,
    concurrency: int,
) -> tuple[list[float], float]:
    paths = build_paths(n, bust_cache)
    semaphore = asyncio.Semaphore(concurrency)
    limits = httpx.Limits(
        max_connections=max(concurrency, 20),
        max_keepalive_connections=max(concurrency, 20),
    )

    async with httpx.AsyncClient(
        base_url=base_url,
        timeout=10.0,
        limits=limits,
    ) as client:
        wall_start = time.perf_counter()
        timings = await asyncio.gather(
            *(timed_get(client, semaphore, path) for path in paths)
        )
        elapsed_s = time.perf_counter() - wall_start

    return list(timings), elapsed_s


def report(label: str, timings: list[float], elapsed_s: float) -> None:
    rps = len(timings) / max(elapsed_s, 1e-6)
    print(
        f"{label:<22} n={len(timings):<4} "
        f"rps={rps:6.1f} req/s  "
        f"p50={statistics.median(timings):7.1f} ms  "
        f"p95={percentile(timings, 95):7.1f} ms  "
        f"mean={statistics.mean(timings):7.1f} ms  "
        f"total={elapsed_s:5.2f}s"
    )


async def async_main(args: argparse.Namespace) -> None:
    # Warm the repeat set first so the "warm" run measures cache hits.
    await run(
        args.base_url,
        len(ENDPOINTS),
        bust_cache=False,
        concurrency=min(args.concurrency, len(ENDPOINTS)),
    )

    cold, cold_s = await run(
        args.base_url,
        args.requests,
        bust_cache=True,
        concurrency=args.concurrency,
    )
    warm, warm_s = await run(
        args.base_url,
        args.requests,
        bust_cache=False,
        concurrency=args.concurrency,
    )

    print(f"Concurrency: {args.concurrency}\n")
    report("cache bypassed (DB)", cold, cold_s)
    report("cache warm (Redis)", warm, warm_s)

    speedup = statistics.median(cold) / max(statistics.median(warm), 0.001)
    throughput_gain = (len(warm) / max(warm_s, 1e-6)) / (
        len(cold) / max(cold_s, 1e-6)
    )
    print(f"\nMedian speed-up: {speedup:.1f}x")
    print(f"Throughput gain: {throughput_gain:.1f}x")

    async with httpx.AsyncClient(timeout=10.0) as client:
        stats_resp = await client.get(f"{args.base_url}/health/cache")
        stats_resp.raise_for_status()
        print(f"Cache stats: {stats_resp.json()}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument(
        "--concurrency",
        type=int,
        default=10,
        help="Number of concurrent in-flight requests (1 = sequential)",
    )
    args = parser.parse_args()
    if args.concurrency < 1:
        parser.error("--concurrency must be at least 1")
    asyncio.run(async_main(args))


if __name__ == "__main__":
    main()