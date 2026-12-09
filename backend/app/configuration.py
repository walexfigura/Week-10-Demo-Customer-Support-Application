"""Application configuration loaded from environment variables.

Values are read (in priority order) from real environment variables, the
repository-level ``.env`` file and the ``backend/.env`` file. Every setting has
a safe local default so the application runs without any configuration, while
each worktree can override ports, database location and secrets independently.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPOSITORY_DIR = BACKEND_DIR.parent

DEFAULT_SESSION_SECRET = "local-development-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPOSITORY_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    backend_host: str = "127.0.0.1"
    backend_port: int = Field(default=8000, ge=1, le=65535)
    # Relative paths are resolved against the backend/ directory.
    database_path: str = "data/development.sqlite3"
    session_secret: str = DEFAULT_SESSION_SECRET
    session_ttl_minutes: int = Field(default=480, ge=1)
    # Comma-separated list of browser origins allowed to call the API directly.
    # Not needed when the Vite dev server proxies /api (the default setup).
    cors_origins: str = ""

    @model_validator(mode="after")
    def _reject_default_secret_in_production(self) -> "Settings":
        if self.app_env == "production" and self.session_secret == DEFAULT_SESSION_SECRET:
            raise ValueError("SESSION_SECRET must be set when APP_ENV=production")
        return self

    @property
    def resolved_database_path(self) -> Path:
        path = Path(self.database_path).expanduser()
        return path if path.is_absolute() else BACKEND_DIR / path

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.resolved_database_path}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
