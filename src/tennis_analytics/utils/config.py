from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

ProductMode = Literal["dev", "test", "prod"]


class DashboardSettings(BaseModel):
    framework: Literal["dash"] = "dash"
    host: str = "127.0.0.1"
    port: int = 8050
    refresh_interval_seconds: int = 15
    enable_diagnostics_panel: bool = True
    show_loading_bars: bool = True


class ModeSettings(BaseModel):
    log_level: str = "INFO"
    diagnostics_level: Literal["standard", "detailed", "exhaustive"] = "standard"
    emit_table_previews: bool = True
    preview_head_rows: int = 5
    preview_tail_rows: int = 5
    show_shape: bool = True
    show_columns: bool = True
    show_dtypes: bool = True
    show_nulls: bool = True
    show_samples: bool = True
    echo_transform_results: bool = True
    persist_diagnostics: bool = False
    fail_fast: bool = False
    show_progress: bool = True


class AppSection(BaseModel):
    name: str = "tennis-analytics-dashboard"
    environment: str = "local"
    product_mode: ProductMode = "dev"
    diagnostics_dir: str = "data/cache/diagnostics"
    dashboard: DashboardSettings = Field(default_factory=DashboardSettings)


class AppConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    app: AppSection
    modes: dict[str, ModeSettings]

    @property
    def active_mode(self) -> ModeSettings:
        return self.modes[self.app.product_mode]


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_app_config(
    path: str | Path = "config/app_config.yaml",
    product_mode: ProductMode | None = None,
) -> AppConfig:
    config_path = Path(path)
    payload = _read_yaml(config_path)

    selected_mode = (
        product_mode
        or os.getenv("TENNIS_ANALYTICS_MODE")
        or payload.get("app", {}).get("product_mode", "dev")
    )

    payload.setdefault("app", {})
    payload["app"]["product_mode"] = selected_mode

    return AppConfig.model_validate(payload)