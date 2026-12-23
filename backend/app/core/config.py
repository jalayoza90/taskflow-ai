from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "TaskFlow AI API"
    app_version: str = "0.1.0"
    database_url: str = "postgresql+psycopg://localhost:5432/taskflow"
    jwt_secret_key: SecretStr = Field(min_length=32)
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    password_reset_expire_minutes: int = 30
    cookie_secure: bool = False
    frontend_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    email_host: str = "localhost"
    email_port: int = 1025
    email_from: str = "TaskFlow AI <no-reply@taskflow.local>"

    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def access_token_expire_seconds(self) -> int:
        return self.access_token_expire_minutes * 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
