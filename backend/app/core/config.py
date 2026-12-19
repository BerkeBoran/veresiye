import os
import sys
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_NAME = "VeresiyeTakip"

IS_FROZEN = getattr(sys, "frozen", False)

BACKEND_DIR = Path(__file__).resolve().parents[2]


def get_data_dir() -> Path:
    if IS_FROZEN:
        data_dir = Path(os.environ.get("APPDATA")) / APP_NAME
    else:
        data_dir = BACKEND_DIR
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_bundle_dir() -> Path:
    if IS_FROZEN:
        return Path(sys._MEIPASS)
    return BACKEND_DIR

DATA_DIR = get_data_dir()
BUNDLE_DIR = get_bundle_dir()

MIGRATIONS_DIR = BUNDLE_DIR / "migrations" if IS_FROZEN else BACKEND_DIR / "alembic"
FRONTEND_DIR = BUNDLE_DIR / "frontend" if IS_FROZEN else BACKEND_DIR.parent / "frontend" / "dist"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=DATA_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    backup_host: str | None = None
    backup_port: int = 22
    backup_user: str | None = None
    backup_host_key: str | None = None
    backup_key_file: str = "backup_key"
    backup_remote_dir: str = "yedekler"
    backup_keep_count: int = Field(default=7, ge=1)
    backup_hour: int = 18
    database_path: Path = DATA_DIR / "veresiye.db"

    @property
    def backup_enabled(self) -> bool:
        return bool(self.backup_host and self.backup_user and self.backup_host_key)

    @property
    def backup_key_path(self) -> Path:
        return DATA_DIR / self.backup_key_file


settings = Settings()