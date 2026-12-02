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
    computers_dir: Path = Field(
        default=Path("examples/computers"),
        validation_alias=AliasChoices("computers_dir", "COMPUTERS_DIR"),
    )
    templates_dir: Path = Field(
        default=Path("templates"),
        validation_alias=AliasChoices("templates_dir", "TEMPLATES_DIR"),
    )
    default_printer_id: str = "virtual:default"
    x3_mac: str = Field(
        default="05:04:00:00:CF:D6",
        validation_alias=AliasChoices("x3_mac", "FERNPRINT_X3_MAC"),
    )
    x3_ssh_target: str = Field(
        default="living-room",
        validation_alias=AliasChoices("x3_ssh_target", "FERNPRINT_X3_SSH_TARGET"),
    )
    x3_remote_dir: str = Field(
        default="~/ThermalPrinterX3",
        validation_alias=AliasChoices("x3_remote_dir", "FERNPRINT_X3_REMOTE_DIR"),
    )
    x3_ssh_identity: str = Field(
        default="",
        validation_alias=AliasChoices("x3_ssh_identity", "FERNPRINT_X3_SSH_IDENTITY"),
    )
    x3_transport: str = Field(
        default="ssh", validation_alias=AliasChoices("x3_transport", "FERNPRINT_X3_TRANSPORT")
    )
    x3_adapter: str = Field(
        default="", validation_alias=AliasChoices("x3_adapter", "FERNPRINT_X3_ADAPTER")
    )
    x3_script_path: str = Field(
        default="/opt/thermal-printer-x3/x3print.py",
        validation_alias=AliasChoices("x3_script_path", "FERNPRINT_X3_SCRIPT_PATH"),
    )
    host: str = "0.0.0.0"
    port: int = 8000
    media_profile: str = "80mm_continuous_adhesive"


settings = Settings()
