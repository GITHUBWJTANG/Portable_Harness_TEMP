from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings


def test_healthz_returns_ok():
    client = TestClient(create_app())
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_readyz_checks_secret_presence_only(monkeypatch):
    monkeypatch.delenv("EXAMPLE_API_KEY", raising=False)
    cfg = Settings(required_secret_names=("EXAMPLE_API_KEY",))
    client = TestClient(create_app(cfg))

    unready = client.get("/readyz")
    assert unready.status_code == 503
    assert unready.json() == {"status": "not_ready", "missing": ["EXAMPLE_API_KEY"]}

    monkeypatch.setenv("EXAMPLE_API_KEY", "present-placeholder")
    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready"}
    assert "present-placeholder" not in ready.text
