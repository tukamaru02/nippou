from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "現場日報"
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    transcription_model: str = "gpt-4o-mini-transcribe"
    report_model: str = "gpt-4o-mini"
    enable_mock_ai: bool = False
    max_upload_mb: int = 25
    data_dir: Path = BASE_DIR / "data"
    upload_dir: Path | None = None
    report_dir: Path | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def apply_derived_paths(self) -> "Settings":
        if self.upload_dir is None:
            self.upload_dir = self.data_dir / "uploads"
        if self.report_dir is None:
            self.report_dir = self.data_dir / "reports"
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
