from functools import lru_cache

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

    @property
    def allowed_origins(self) -> list[str]:
        """Parse a comma-separated origin list without enabling wildcard credentials."""
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
