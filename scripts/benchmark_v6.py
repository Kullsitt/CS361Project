"""Simple stdlib load/latency benchmark for FRWS V6 Critical Path."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.request


def login(base_url: str, email: str, password: str) -> str:
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/login",
        data=json.dumps({"email": email, "password": password}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "frws-v6-bench"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        return payload["access_token"]


def hit_endpoint(url: str, token: str) -> tuple[int, float]:
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}", "User-Agent": "frws-v6-bench"},
        method="GET",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            resp.read()
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return resp.status, elapsed_ms
    except urllib.error.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return exc.code, elapsed_ms
    except Exception:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return 0, elapsed_ms


def percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    idx = max(0, min(len(sorted_values) - 1, math.ceil(pct * len(sorted_values)) - 1))
    return sorted_values[idx]


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark FRWS V6 Critical Path")
    parser.add_argument("--base-url", default="http://54.83.121.231/api", help="API base URL")
    parser.add_argument("--path", default="/workloads/officer/dashboard", help="Endpoint path")
    parser.add_argument("--email", default=os.environ.get("FRWS_TEST_EMAIL", ""), help="Login email")
    parser.add_argument("--password", default=os.environ.get("FRWS_TEST_PASSWORD", ""), help="Login password")
    parser.add_argument("--requests", type=int, default=40, help="Total requests")
    parser.add_argument("--concurrency", type=int, default=5, help="Concurrent workers")
    args = parser.parse_args()

    if not args.email or not args.password:
        print("Error: provide --email and --password (or FRWS_TEST_EMAIL / FRWS_TEST_PASSWORD).", file=sys.stderr)
        return 1

    token = login(args.base_url, args.email, args.password)
    target_url = f"{args.base_url.rstrip('/')}{args.path}"

    # Warm-up 1 request (excluded from metrics)
    hit_endpoint(target_url, token)

    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        results = list(pool.map(lambda _: hit_endpoint(target_url, token), range(args.requests)))
    wall_sec = time.perf_counter() - t0

    latencies = sorted(ms for _, ms in results)
    ok_count = sum(1 for status, _ in results if 200 <= status < 300)
    err_count = len(results) - ok_count
    err_rate = (err_count / len(results)) * 100.0 if results else 0.0
    throughput = len(results) / wall_sec if wall_sec > 0 else 0.0

    print("=== FRWS V6 Benchmark Result ===")
    print(f"Target       : {target_url}")
    print(f"Requests     : {len(results)} (concurrency={args.concurrency})")
    print(f"Wall time    : {wall_sec:.2f} s")
    print(f"Success/Fail : {ok_count}/{err_count} (Error rate: {err_rate:.2f}%)")
    print(f"Throughput   : {throughput:.2f} req/s")
    print(f"Avg Latency  : {statistics.mean(latencies):.2f} ms")
    print(f"P50 Latency  : {percentile(latencies, 0.50):.2f} ms")
    print(f"P95 Latency  : {percentile(latencies, 0.95):.2f} ms")
    print(f"Min / Max    : {latencies[0]:.2f} ms / {latencies[-1]:.2f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
