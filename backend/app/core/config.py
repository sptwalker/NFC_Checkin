from functools import lru_cache

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NFC Check-in"
    environment: str = "development"
    business_timezone: str = "Asia/Shanghai"
    database_url: str = "postgresql+psycopg://nfc:nfc@localhost:5432/nfc_checkin"
    redis_url: str | None = None

    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    auth_cookie_name: str = "nfc_checkin_token"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    admin_web_url: AnyHttpUrl | str = "http://localhost:5173"
    mobile_web_url: AnyHttpUrl | str = "http://localhost:5174"
    backend_public_url: AnyHttpUrl | str = "http://localhost:8000"
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
        ]
    )

    feishu_app_id: str = ""
    feishu_app_secret: str = ""
    feishu_redirect_uri: str = "http://localhost:8000/api/auth/feishu/callback"
    initial_admin_feishu_open_id: str = ""
    allow_mock_auth: bool = True
    auto_create_tables: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
