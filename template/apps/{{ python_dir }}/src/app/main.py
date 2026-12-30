"""Minimal HTTP service with liveness and readiness probes."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.settings import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    application = FastAPI(title="app", docs_url=None, redoc_url=None)

    @application.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/readyz", response_model=None)
    def readyz() -> dict[str, str] | JSONResponse:
        missing = cfg.missing_secrets()
        if missing:
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "missing": missing},
            )
        return {"status": "ready"}

    return application


app = create_app()
