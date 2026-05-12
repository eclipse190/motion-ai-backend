from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    allow_client_dev_mode: bool = Field(default=True, alias="ALLOW_CLIENT_DEV_MODE")
    allowed_origins: str = Field(default="*", alias="ALLOWED_ORIGINS")
    analysis_mode: str = Field(default="frame_extraction", alias="ANALYSIS_MODE")
    storage_mode: str = Field(default="local", alias="STORAGE_MODE")
    data_dir_name: str = Field(default="data", alias="DATA_DIR")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-5.5", alias="OPENAI_MODEL")
    tba_api_key: str | None = Field(default=None, alias="TBA_API_KEY")

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def data_dir(self) -> Path:
        return BASE_DIR / self.data_dir_name

    @property
    def jobs_dir(self) -> Path:
        return self.data_dir / "jobs"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def videos_dir(self) -> Path:
        return self.data_dir / "videos"

    @property
    def frames_dir(self) -> Path:
        return self.data_dir / "frames"

    @property
    def allowed_origins_list(self) -> list[str]:
        if self.allowed_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


def ensure_data_directories(settings: Settings) -> None:
    for directory in (
        settings.data_dir,
        settings.jobs_dir,
        settings.reports_dir,
        settings.videos_dir,
        settings.frames_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
