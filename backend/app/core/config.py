from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://localhost/blindspot"
    jwt_secret: str = ""
    jwt_minutes: int = Field(default=30, ge=1, le=1440)
    cors_origins: list[str] = []
    max_request_bytes: int = Field(default=1048576, ge=1024)

    def require_secret(self) -> str:
        if len(self.jwt_secret) < 32 or self.jwt_secret.startswith("replace-"):
            raise RuntimeError("JWT_SECRET must contain at least 32 characters")
        return self.jwt_secret


@lru_cache
def get_settings() -> Settings:
    return Settings()
