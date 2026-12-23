from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="QUNDAR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Qundar API"
    app_version: str = "0.1.0"
    environment: str = "development"
    cors_origins: str = ""

    # Provider credentials are optional at startup so health checks remain usable.
    serper_api_key: str | None = None
    anthropic_api_key: str | None = None
    anthropic_model: str = ""

    # Central resource limits. Later retrieval/orchestration stages must consume
    # these settings rather than inventing unbounded per-request limits.
    max_input_chars: int = Field(default=20000, ge=12, le=50000)
    max_claims_per_investigation: int = Field(default=3, ge=1, le=10)
    max_sources_per_claim: int = Field(default=5, ge=1, le=10)
    max_total_sources_per_investigation: int = Field(default=15, ge=1, le=50)
    max_request_body_bytes: int = Field(default=600_000, ge=1024, le=2_000_000)
    max_source_bytes: int = Field(default=1_000_000, ge=1024, le=5_000_000)
    max_redirects: int = Field(default=3, ge=0, le=5)
    request_timeout_seconds: float = Field(default=180.0, ge=5.0, le=240.0)
    provider_timeout_seconds: float = Field(default=15.0, ge=1.0, le=60.0)
    max_concurrent_investigations: int = Field(default=3, ge=1, le=20)
    rate_limit_enabled: bool = True
    rate_limit_requests_per_minute: int = Field(default=10, ge=1, le=1000)
    rate_limit_investigations_per_minute: int = Field(default=5, ge=1, le=100)
    rate_limit_window_seconds: int = Field(default=60, ge=10, le=3600)
    rate_limit_max_clients: int = Field(default=10000, ge=100, le=100000)

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: str) -> str:
        for origin in (part.strip() for part in value.split(",")):
            if not origin:
                continue
            try:
                parsed = urlsplit(origin)
                hostname = parsed.hostname
                # Accessing .port also validates malformed and out-of-range ports.
                parsed.port
            except ValueError as exc:
                raise ValueError(
                    "CORS entries must be valid explicit HTTP(S) origins."
                ) from exc

            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.netloc
                or not hostname
                or "*" in hostname
                or parsed.netloc.endswith(":")
                or parsed.path not in {"", "/"}
                or parsed.query
                or parsed.fragment
                or parsed.username
                or parsed.password
            ):
                raise ValueError("CORS entries must be explicit HTTP(S) origins.")
        return value

    @property
    def allowed_origins(self) -> list[str]:
        """Parse a comma-separated list of explicit web origins."""
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
