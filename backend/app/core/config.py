from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "production"
    database_url: str = "postgresql+asyncpg://rbia_app:change_me_in_prod@localhost:5432/sfb_rbia"
    secret_key: str = "replace-with-64-byte-csprng-secret"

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
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = "rbia-noreply@yourbank.com"

    # Private / On-Prem Zero-Data-Retention LLM endpoint (never public training endpoints)
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "llama3.1:8b"
    llm_timeout_seconds: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
