from __future__ import annotations

from pathlib import Path

from tennis_analytics.data_ingestion.base import TennisSource
from tennis_analytics.data_ingestion.mock_source import MockTennisSource
from tennis_analytics.utils.config import load_all_configs


def build_source(repo_root: Path) -> TennisSource:
    configs = load_all_configs(repo_root)
    provider = configs["data"]["sources"]["live_match_state"]["provider"]
    if provider == "mock":
        return MockTennisSource()
    raise NotImplementedError(f"Unsupported provider: {provider}")
