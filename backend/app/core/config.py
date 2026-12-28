from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SECRET_PREFIXES = ("replace-with-", "change_me", "changeme", "default", "secret")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "production"
    database_url: str = "postgresql+asyncpg://rbia_app:change_me_in_prod@postgres:5432/sfb_rbia"
    secret_key: str = ""
    av_scan_enabled: bool = False

    otp_ttl_minutes: int = 5
    otp_max_attempts: int = 3
    otp_rate_limit_max: int = 3
    otp_rate_limit_window_minutes: int = 15

    session_timeout_minutes: int = 30
    session_cookie_name: str = "rbia_session"
    cookie_secure: bool = False

    magic_link_ttl_days: int = 7
    magic_session_ttl_minutes: int = 30
    frontend_origin: str = "http://localhost:3000"

    # Real production SMTP via aiosmtplib
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_use_tls: bool = False
    smtp_starttls: bool = True
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = "rbia-noreply@yourbank.com"

    # Private / On-Prem Zero-Data-Retention LLM endpoint (never public training endpoints)
    llm_base_url: str = ""
    llm_allowed_hosts: str = ""
    llm_api_key: str = ""
    llm_model: str = "llama3.1:8b"
    llm_timeout_seconds: int = 30
    enable_api_docs: bool = False

    @model_validator(mode="after")
    def _validate_production_secrets(self) -> "Settings":
        env = self.app_env.strip().lower()
        if env not in ("development", "dev", "local", "test"):
            key = (self.secret_key or "").strip()
            low = key.lower()
            if len(key) < 32 or any(low.startswith(p) for p in _PLACEHOLDER_SECRET_PREFIXES):
                raise ValueError(
                    "SECRET_KEY must be a non-placeholder value of at least 32 characters in non-local environments."
                )
            if "change_me" in (self.database_url or "").lower():
                raise ValueError("DATABASE_URL must not use the default 'change_me' placeholder password.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in non-local environments.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
