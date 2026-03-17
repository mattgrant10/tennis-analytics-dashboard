from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class ProviderSettings(BaseModel):
    enabled: bool = True
    malformed_variant: str = "none"
    latency_ms: int = 0
    refresh_interval_seconds: int = 15
    cache_enabled: bool = False


class DataPaths(BaseModel):
    raw_dir: str = "data/raw"
    interim_dir: str = "data/interim"
    processed_dir: str = "data/processed"
    cache_dir: str = "data/cache"


class DataSection(BaseModel):
    default_source: str = "mock"
    supported_tours: list[str] = Field(default_factory=lambda: ["ATP", "WTA"])
    supported_resolutions: list[str] = Field(
        default_factory=lambda: ["match_snapshot", "game", "point"]
    )
    source_categories: list[str] = Field(
        default_factory=lambda: [
            "live_match_state",
            "tournament_metadata",
            "player_context",
            "historical_match_data",
            "analytical_support_data",
        ]
    )
    sources: dict[str, ProviderSettings] = Field(default_factory=dict)
    paths: DataPaths = Field(default_factory=DataPaths)


class DataConfig(BaseModel):
    model_config = ConfigDict(extra="allow")
    data: DataSection


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_data_config(path: str | Path = "config/data_config.yaml") -> DataConfig:
    payload = _read_yaml(Path(path))
    return DataConfig.model_validate(payload)