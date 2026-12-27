"""Application settings for ArogyaMitra-AI.

PostgreSQL and external AI providers are optional. By default, patient accounts
and sessions use a lightweight local SQLite database. Never hardcode API keys.
"""

from functools import lru_cache
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

VALID_AI_PROVIDERS = ("none", "openai_compatible", "gemini")
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Environment-backed configuration values."""

    app_name: str = "ArogyaMitra-AI"
    app_env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000

    # Optional PostgreSQL connection string, e.g.:
    # postgresql+psycopg://user:password@localhost:5432/arogyamitra
    database_url: Optional[str] = None

    # Lightweight default SQLite database file (used when DATABASE_URL is empty)
    sqlite_db_path: str = "arogyamitra.db"

    # Patient session cookie configuration
    session_cookie_name: str = "arogyamitra_session"
    session_ttl_hours: int = Field(default=24, ge=1, le=720)
    # Keep False for local HTTP development; set True in HTTPS production!
    cookie_secure: bool = False

    # Optional AI provider settings (leave AI_PROVIDER=none for safe fallback mode)
    ai_provider: str = "none"
    ai_api_key: Optional[str] = None
    ai_model: Optional[str] = None
    ai_base_url: Optional[str] = None
    ai_timeout_seconds: float = Field(default=20.0, gt=0.0, le=60.0)
    ai_max_message_length: int = Field(default=1000, ge=100, le=4000)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def database_configured(self) -> bool:
        """Return True only when an explicit DATABASE_URL is provided."""
        return bool(self.database_url and self.database_url.strip())

    @property
    def resolved_database_url(self) -> str:
        """Return DATABASE_URL if set, else a local SQLite SQLAlchemy URL."""
        if self.database_configured:
            return self.database_url.strip()
        if self.sqlite_db_path == ":memory:":
            return "sqlite:///:memory:"
        path = Path(self.sqlite_db_path)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return f"sqlite:///{path.as_posix()}"

    @property
    def normalized_ai_provider(self) -> str:
        """Return a lowercase AI provider identifier."""
        value = (self.ai_provider or "none").strip().lower()
        return value if value in VALID_AI_PROVIDERS else "none"

    @property
    def has_api_key(self) -> bool:
        """Return True when a non-empty AI_API_KEY is set."""
        return bool(self.ai_api_key and self.ai_api_key.strip())

    @property
    def resolved_ai_base_url(self) -> str:
        """Return base URL for openai_compatible providers."""
        if self.ai_base_url and self.ai_base_url.strip():
            return self.ai_base_url.strip().rstrip("/")
        return "https://api.openai.com/v1"

    @property
    def resolved_ai_model(self) -> str:
        """Return configured model name or a lightweight default."""
        if self.ai_model and self.ai_model.strip():
            return self.ai_model.strip()
        if self.normalized_ai_provider == "gemini":
            return "gemini-2.5-flash"
        if self.normalized_ai_provider == "openai_compatible":
            return "gpt-4o-mini"
        return ""

    @property
    def is_local_ai_base_url(self) -> bool:
        """Allow keyless calls only when AI_BASE_URL explicitly points to localhost."""
        if not self.ai_base_url or not self.ai_base_url.strip():
            return False
        parsed = urlparse(self.ai_base_url.strip())
        return parsed.hostname in ("localhost", "127.0.0.1", "::1")

    @property
    def ai_configured(self) -> bool:
        """Return True when the configured AI provider has enough settings to run."""
        provider = self.normalized_ai_provider
        if provider == "gemini":
            return self.has_api_key
        if provider == "openai_compatible":
            return self.has_api_key or self.is_local_ai_base_url
        return False


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
