from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppDashboardSettings(BaseModel):
    framework: str
    title: str
    refresh_interval_seconds: int
    preserve_live_context: bool = True
    default_page: str = "live_match"
    show_debug_panels: bool = False


class AppSettings(BaseModel):
    name: str
    environment: str
    log_level: str = "INFO"
    timezone: str = "UTC"


class RuntimeConfig(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")
    data_provider_override: str | None = None
    compute_backend_override: str | None = None


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping at {path}, got {type(data).__name__}")
    return data


def load_all_configs(repo_root: Path) -> dict[str, dict[str, Any]]:
    config_dir = repo_root / "config"
    return {
        "app": load_yaml(config_dir / "app_config.yaml"),
        "data": load_yaml(config_dir / "data_config.yaml"),
        "compute": load_yaml(config_dir / "compute_config.yaml"),
    }
