from __future__ import annotations

from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///data/fernprint.db"
    artifact_dir: Path = Field(
        default=Path("data/artifacts"),
        validation_alias=AliasChoices("artifact_dir", "ARTIFACT_DIR"),
    )
    virtual_print_dir: Path = Field(
        default=Path("data/artifacts/virtual-print"),
        validation_alias=AliasChoices(
            "virtual_print_dir", "FERNPRINT_VIRTUAL_DIR", "VIRTUAL_PRINT_DIR"
        ),
    )
    templates_dir: Path = Field(
        default=Path("templates"),
        validation_alias=AliasChoices("templates_dir", "TEMPLATES_DIR"),
    )
    default_printer_id: str = "virtual:default"
    host: str = "0.0.0.0"
    port: int = 8000
    media_profile: str = "80mm_continuous_adhesive"


settings = Settings()