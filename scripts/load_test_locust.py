"""Locust load-test scenarios and standalone quick benchmark for CreatorLens AI (K-3)."""

from __future__ import annotations

import argparse
import pathlib
import statistics
import sys
import time

import httpx


def run_quick_benchmark(base_url: str, requests_count: int = 30, *, in_process: bool = False) -> int:
    """Run a lightweight sequential latency probe against local health & OpenAPI endpoints."""
    latencies_ms: list[float] = []
    if in_process:
        root = pathlib.Path(__file__).resolve().parent.parent
        sys.path.insert(0, str(root / "backend"))
        from app.main import app
        from fastapi.testclient import TestClient

        with TestClient(app) as client:
            for i in range(requests_count):
                path = "/api/v1/health" if i % 2 == 0 else "/openapi.json"
                t0 = time.perf_counter()
                resp = client.get(path)
                elapsed = (time.perf_counter() - t0) * 1000.0
                if resp.status_code != 200:
                    print(f"ERROR: {path} returned HTTP {resp.status_code}")
                    return 1
                latencies_ms.append(elapsed)
    else:
        with httpx.Client(base_url=base_url, timeout=10.0) as client:
            for i in range(requests_count):
                path = "/api/v1/health" if i % 2 == 0 else "/api/v1/demo/overview"
                t0 = time.perf_counter()
                resp = client.get(path)
                elapsed = (time.perf_counter() - t0) * 1000.0
                if resp.status_code != 200:
                    print(f"ERROR: {path} returned HTTP {resp.status_code}")
                    return 1
                latencies_ms.append(elapsed)

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[int(0.95 * (len(latencies_ms) - 1))]
    print(f"Completed {requests_count} requests -> p50={p50:.1f}ms, p95={p95:.1f}ms")
    return 0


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
