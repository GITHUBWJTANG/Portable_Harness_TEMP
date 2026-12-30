import time

from fastapi.testclient import TestClient

from app.main import create_app

P95_BUDGET_SECONDS = 0.025


def test_healthz_p95_latency_within_budget():
    client = TestClient(create_app())
    client.get("/healthz")  # warmup
    samples: list[float] = []
    for _ in range(40):
        start = time.perf_counter()
        res = client.get("/healthz")
        samples.append(time.perf_counter() - start)
        assert res.status_code == 200
    samples.sort()
    p95 = samples[int(len(samples) * 0.95) - 1]
    assert p95 <= P95_BUDGET_SECONDS, f"p95={p95:.4f}s exceeded {P95_BUDGET_SECONDS}s"
