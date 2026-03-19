from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class ProviderSettings(BaseModel):
    model_config = ConfigDict(extra="allow")

    enabled: bool = True
    malformed_variant: str = "none"
    latency_ms: int = 0
    refresh_interval_seconds: int = 15
    cache_enabled: bool = False

    provider: str | None = None
    robots_url: str | None = None
    landing_urls: list[str] = Field(default_factory=list)
    sitemap_urls: list[str] = Field(default_factory=list)
    prefer_sitemaps: bool = True
    max_sitemap_children: int = 2
    max_tournament_urls: int = 6
    max_player_urls: int = 8
    max_match_urls: int = 8
    request_timeout_seconds: int = 20
    rate_limit_per_minute: int = 20
    cache_ttl_seconds: int = 120
    user_agent: str = "tennis-analytics-dashboard/0.1"
    fixture_mode: bool = False
    fixture_dir: str | None = None
    workspace_dir: str | None = None
    node_command: str = "node"
    npm_command: str = "npm"
    npm_script: str = "scrape"
    build_before_run: bool = False
    browser_mode: bool = False
    browser_headless: bool = True
    browser_wait_ms: int = 4000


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
