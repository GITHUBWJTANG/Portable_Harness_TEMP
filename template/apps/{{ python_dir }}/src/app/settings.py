"""Runtime settings with presence-only secret checks."""

from __future__ import annotations

import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    required_secret_names: tuple[str, ...] = ()

    def missing_secrets(self) -> list[str]:
        """Return names of unset required secrets without reading or logging values."""
        return [name for name in self.required_secret_names if not bool(os.environ.get(name))]

    def is_ready(self) -> bool:
        return len(self.missing_secrets()) == 0
