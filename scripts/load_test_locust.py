"""Locust load-test scenarios and standalone quick benchmark for CreatorLens AI (K-3)."""

from __future__ import annotations

import argparse
import pathlib
import statistics
import sys
import time
from collections.abc import Callable
from typing import Any

import httpx


def _measure_requests(get_fn: Callable[[str], Any], paths: tuple[str, str], count: int) -> int:
    count = max(1, count)
    latencies_ms: list[float] = []
    for i in range(count):
        path = paths[i % 2]
        t0 = time.perf_counter()
        resp = get_fn(path)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        if resp.status_code != 200:
            print(f"ERROR: {path} returned HTTP {resp.status_code}")
            return 1

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[int(0.95 * (len(latencies_ms) - 1))]
    print(f"Completed {count} requests -> p50={p50:.1f}ms, p95={p95:.1f}ms")
    return 0


def run_quick_benchmark(base_url: str, requests_count: int = 30, *, in_process: bool = False) -> int:
    """Run a lightweight sequential latency probe against local or live endpoints."""
    if in_process:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "backend"))
        from app.main import app
        from fastapi.testclient import TestClient

        with TestClient(app) as client:
            return _measure_requests(client.get, ("/api/v1/health", "/openapi.json"), requests_count)

    with httpx.Client(base_url=base_url, timeout=10.0) as client:
        return _measure_requests(
            client.get, ("/api/v1/health", "/api/v1/demo/overview"), requests_count
        )


try:
    from locust import HttpUser, between, task

    class CreatorLensUser(HttpUser):  # type: ignore[misc]
        """Simulates typical dashboard, analytics findings, and sync traffic."""

        wait_time = between(1, 3)

        @task(4)
        def check_health(self) -> None:
            self.client.get("/api/v1/health")

        @task(3)
        def demo_overview(self) -> None:
            self.client.get("/api/v1/demo/overview")

        @task(1)
        def readiness_probe(self) -> None:
            self.client.get("/api/v1/ready")
except ImportError:
    pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CreatorLens quick HTTP load probe")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=30)
    parser.add_argument("--in-process", action="store_true")
    args = parser.parse_args()
    raise SystemExit(run_quick_benchmark(args.base_url, args.requests, in_process=args.in_process))
