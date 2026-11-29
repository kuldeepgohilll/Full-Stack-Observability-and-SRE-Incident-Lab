"""Open-loop load generator that also reports SLI numbers.

  python loadgen/loadgen.py --url http://localhost:8080 --rps 20 --duration 60 --out results.json
  --duration 0 runs forever (used by the compose `loadgen` service).
"""
import argparse
import asyncio
import json
import random
import statistics
import time

import httpx

SKUS = ["sku-book", "sku-mug", "sku-shirt", "sku-poster"]


async def one(client, base, lat, codes):
    start = time.perf_counter()
    try:
        if random.random() < 0.8:
            r = await client.post(f"{base}/api/checkout", json={"sku": random.choice(SKUS), "qty": random.randint(1, 3)})
        else:
            r = await client.get(f"{base}/api/products")
        code = r.status_code
    except httpx.HTTPError:
        code = 599
    lat.append(time.perf_counter() - start)
    codes.append(code)


def pct(sorted_vals, p):
    return sorted_vals[min(len(sorted_vals) - 1, int(len(sorted_vals) * p))] if sorted_vals else float("nan")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8080")
    ap.add_argument("--rps", type=float, default=10)
    ap.add_argument("--duration", type=float, default=30)
    ap.add_argument("--slo-latency", type=float, default=0.3)
    ap.add_argument("--out")
    a = ap.parse_args()
    lat, codes, tasks = [], [], []
    t0 = time.perf_counter()
    async with httpx.AsyncClient(timeout=5.0, limits=httpx.Limits(max_connections=200)) as client:
        n = 0
        while a.duration == 0 or time.perf_counter() - t0 < a.duration:
            tasks.append(asyncio.create_task(one(client, a.url, lat, codes)))
            n += 1
            await asyncio.sleep(max(0, t0 + n / a.rps - time.perf_counter()))
        await asyncio.gather(*tasks)
    s = sorted(lat)
    errors = sum(1 for c in codes if c >= 500)
    slow = sum(1 for x in lat if x > a.slo_latency)
    res = {
        "requests": len(codes), "duration_s": round(time.perf_counter() - t0, 1), "target_rps": a.rps,
        "error_ratio": round(errors / len(codes), 5), "availability": round(1 - errors / len(codes), 5),
        "p50_ms": round(pct(s, .50) * 1000, 1), "p95_ms": round(pct(s, .95) * 1000, 1),
        "p99_ms": round(pct(s, .99) * 1000, 1), "mean_ms": round(statistics.mean(lat) * 1000, 1),
        f"fraction_under_{int(a.slo_latency * 1000)}ms": round(1 - slow / len(lat), 5),
    }
    print(json.dumps(res, indent=2))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(res, f, indent=2)


if __name__ == "__main__":
    asyncio.run(main())
