from __future__ import annotations

from pathlib import Path

import pytest

from tennis_analytics.data_ingestion.config import ProviderSettings
from tennis_analytics.data_ingestion.contracts import (
    ResolutionLevel,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.data_ingestion.exceptions import (
    IngestionError,
    UnsupportedSourceProviderError,
)
from tennis_analytics.data_ingestion.factory import (
    build_source_provider,
    fetch_source_bundle,
)
from tennis_analytics.data_ingestion.mock_source import MockTennisDataSource
from tennis_analytics.pipeline import run_pipeline
from tennis_analytics.utils.config import AppConfig
from tennis_analytics.utils.diagnostics import DiagnosticsCollector
from tennis_analytics.utils.logging import configure_logging


def _config(tmp_path: Path, mode: str = "test") -> AppConfig:
    return AppConfig.model_validate(
        {
            "app": {
                "name": "tennis-analytics-dashboard-test",
                "environment": "test",
                "product_mode": mode,
                "diagnostics_dir": str(tmp_path / "diagnostics"),
                "dashboard": {
                    "framework": "dash",
                    "host": "127.0.0.1",
                    "port": 8050,
                    "refresh_interval_seconds": 15,
                    "enable_diagnostics_panel": True,
                    "show_loading_bars": True,
                },
            },
            "modes": {
                "dev": {
                    "log_level": "DEBUG",
                    "diagnostics_level": "detailed",
                    "emit_table_previews": True,
                    "preview_head_rows": 5,
                    "preview_tail_rows": 5,
                    "show_shape": True,
                    "show_columns": True,
                    "show_dtypes": True,
                    "show_nulls": True,
                    "show_samples": True,
                    "echo_transform_results": True,
                    "persist_diagnostics": False,
                    "fail_fast": False,
                    "show_progress": False,
                },
                "test": {
                    "log_level": "DEBUG",
                    "diagnostics_level": "exhaustive",
                    "emit_table_previews": True,
                    "preview_head_rows": 5,
                    "preview_tail_rows": 5,
                    "show_shape": True,
                    "show_columns": True,
                    "show_dtypes": True,
                    "show_nulls": True,
                    "show_samples": True,
                    "echo_transform_results": True,
                    "persist_diagnostics": False,
                    "fail_fast": True,
                    "show_progress": False,
                },
                "prod": {
                    "log_level": "INFO",
                    "diagnostics_level": "standard",
                    "emit_table_previews": False,
                    "preview_head_rows": 3,
                    "preview_tail_rows": 3,
                    "show_shape": True,
                    "show_columns": False,
                    "show_dtypes": False,
                    "show_nulls": False,
                    "show_samples": False,
                    "echo_transform_results": False,
                    "persist_diagnostics": False,
                    "fail_fast": False,
                    "show_progress": False,
                },
            },
        }
    )


def test_mock_source_bundle_returns_expected_tables(tmp_path: Path) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    result = fetch_source_bundle(config, diagnostics, provider_name="mock")

    expected_tables = {
        "raw_players",
        "raw_tournaments",
        "raw_live_matches",
        "raw_game_states",
        "raw_point_events",
        "raw_historical_player_matches",
        "raw_head_to_head",
    }
    assert expected_tables.issubset(result.tables.keys())
    assert result.error_count == 0
    assert set(result.tables["raw_players"]["tour"].unique()) == {"ATP", "WTA"}


def test_mock_source_can_filter_to_atp_only(tmp_path: Path) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    provider = MockTennisDataSource(
        settings=ProviderSettings(
            enabled=True,
            malformed_variant="none",
            latency_ms=0,
            refresh_interval_seconds=15,
            cache_enabled=False,
        )
    )
    request = SourceRequest(
        categories=tuple(SourceCategory),
        tours=("ATP",),
        resolutions=(
            ResolutionLevel.MATCH_SNAPSHOT,
            ResolutionLevel.GAME,
            ResolutionLevel.POINT,
        ),
        product_mode="test",
    )

    result = provider.fetch(request=request, diagnostics=diagnostics)

    assert set(result.tables["raw_players"]["tour"].unique()) == {"ATP"}
    assert set(result.tables["raw_live_matches"]["tour"].unique()) == {"ATP"}
    assert set(result.tables["raw_historical_player_matches"]["tour"].unique()) == {"ATP"}


def test_missing_required_columns_become_controlled_ingestion_issues(
    tmp_path: Path,
) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    result = fetch_source_bundle(
        config,
        diagnostics,
        provider_name="mock",
        malformed_variant="missing_player_tour",
    )

    assert result.has_errors is True
    issue_frame = result.issue_frame()

    assert "MISSING_REQUIRED_COLUMNS" in issue_frame["code"].tolist()
    assert "raw_players" in issue_frame["table_name"].tolist()


def test_unknown_provider_raises_clean_exception() -> None:
    with pytest.raises(UnsupportedSourceProviderError):
        build_source_provider(provider_name="definitely_not_real")


def test_pipeline_fail_fast_raises_on_ingestion_errors(tmp_path: Path) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)

    with pytest.raises(IngestionError):
        run_pipeline(
            config=config,
            logger=logger,
            provider_name="mock",
            malformed_variant="missing_player_tour",
        )


def test_pipeline_returns_partial_artifacts_when_fail_fast_disabled(
    tmp_path: Path,
) -> None:
    config = _config(tmp_path, mode="dev")
    logger = configure_logging(config)

    artifacts = run_pipeline(
        config=config,
        logger=logger,
        provider_name="mock",
        malformed_variant="missing_player_tour",
    )

    assert "ingestion_issues" in artifacts.tables
    assert "ingestion_metadata" in artifacts.tables
    assert "players_norm" not in artifacts.tables