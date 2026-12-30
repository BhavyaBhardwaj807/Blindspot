from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    database_url: str = "postgresql+psycopg://localhost/blindspot"
    database_schema: str = ""
    research_system_id: str = ""
    jwt_secret: str = ""
    jwt_minutes: int = Field(default=30, ge=1, le=1440)
    cors_origins: list[str] = []
    max_request_bytes: int = Field(default=1048576, ge=1024)
    app_env: str = "development"
    demo_mode: bool = False
    demo_viewer_email: str = ""
    demo_database_system_id: str = ""

    def require_secret(self) -> str:
        if len(self.jwt_secret) < 32 or self.jwt_secret.lower().startswith(
            ("replace-", "replace_")
        ):
            raise RuntimeError("JWT_SECRET must contain at least 32 characters")
        return self.jwt_secret

    def validate_deployment(self):
        self.require_secret()
        if self.app_env != "production":
            return
        if not self.demo_mode or not self.demo_viewer_email:
            raise RuntimeError("Production release requires read-only demo mode and viewer email")
        if not self.database_url.startswith("postgresql+psycopg://"):
            raise RuntimeError("Production requires PostgreSQL")
        if self.research_system_id or self.database_schema:
            raise RuntimeError("Production must use a separate demo database")
        if not self.demo_database_system_id.isdigit():
            raise RuntimeError("Production requires the pinned demo database system ID")
        if not self.cors_origins or any(
            urlsplit(origin).scheme != "https"
            or not urlsplit(origin).hostname
            or urlsplit(origin).username
            or urlsplit(origin).path not in ("", "/")
            or urlsplit(origin).query
            or urlsplit(origin).fragment
            or urlsplit(origin).hostname in ("localhost", "127.0.0.1", "::1")
            for origin in self.cors_origins
        ):
            raise RuntimeError("Production requires explicit HTTPS CORS origins")


@lru_cache
def get_settings() -> Settings:
    return Settings()
