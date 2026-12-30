"""Runtime settings with presence-only secret checks."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _dotenv_present_keys() -> set[str]:
    """Return variable names set to non-empty values in `.env` without storing values."""
    present: set[str] = set()
    for candidate in (Path(".env"), Path("../../.env")):
        if not candidate.is_file():
            continue
        for raw in candidate.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            if key.strip() and val.strip():
                present.add(key.strip())
    return present


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    required_secret_names: tuple[str, ...] = ()

    def missing_secrets(self) -> list[str]:
        """Return names of unset required secrets without reading or logging values."""
        dotenv_keys = _dotenv_present_keys()
        return [
            name
            for name in self.required_secret_names
            if not bool(os.environ.get(name)) and name not in dotenv_keys
        ]

    def is_ready(self) -> bool:
        return len(self.missing_secrets()) == 0
