from fastapi.testclient import TestClient

from app.main import app


def test_app_boots_and_serves_probes():
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200
        assert client.get("/does-not-exist").status_code == 404
