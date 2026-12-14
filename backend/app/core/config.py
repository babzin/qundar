from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import field_validator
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
    serper_api_key: str | None = None
    anthropic_api_key: str | None = None
    anthropic_model: str = ""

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
