"""Application settings (12-factor, enterprise-style)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, RedisDsn, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven configuration with safe local defaults."""

    model_config = SettingsConfigDict(
        env_prefix="WB_",
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "whitebox-enterprise-lab"
    environment: Literal["local", "dev", "staging", "prod"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    redis_url: RedisDsn = Field(default="redis://127.0.0.1:6379/0")

    redis_health_check_interval: int = 30

    redis_socket_connect_timeout: float = 2.0

    redis_socket_timeout: float = 2.5

    redis_retry_on_timeout: bool = True

    idempotency_ttl_seconds: int = 86_400

    risk_facet_cache_ttl_seconds: int = 3_600

    audit_stream_maxlen: int = 2_000

    schema_export_base: str = Field(
        default=".",
        description="Base path (repo root) used when exporting JSON Schemas to schemas/json/",
    )

    cors_allow_origins: str = Field(
        default="",
        description="Comma-separated Browser origins when API is hit directly (e.g. http://localhost:5173)",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins_list(self) -> list[str]:
        return [chunk.strip() for chunk in self.cors_allow_origins.split(",") if chunk.strip()]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def redis_url_str(self) -> str:
        return str(self.redis_url)
