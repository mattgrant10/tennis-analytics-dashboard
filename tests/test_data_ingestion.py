from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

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
from tennis_analytics.data_ingestion.typescript_source import (
    TypeScriptSofascoreDataSource,
)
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


def test_build_source_provider_supports_typescript_scrape() -> None:
    provider = build_source_provider(provider_name="typescript_scrape")
    assert provider.provider_name == "typescript_scrape"


def test_typescript_source_can_bridge_cli_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    workspace_dir = tmp_path / "sofascore-ts-scraper"
    workspace_dir.mkdir()
    (workspace_dir / "package.json").write_text("{}", encoding="utf-8")

    payload = {
        "provider_name": "sofascore_tennis_typescript",
        "metadata": {
            "fixture_mode": True,
            "browser_mode": False,
        },
        "tables": {
            "raw_players": [
                {
                    "player_id": "player_a",
                    "player_name": "Player A",
                    "tour": "ATP",
                    "ranking": 1,
                    "handedness": "R",
                },
                {
                    "player_id": "player_b",
                    "player_name": "Player B",
                    "tour": "ATP",
                    "ranking": 2,
                    "handedness": "L",
                },
            ],
            "raw_tournaments": [
                {
                    "tournament_id": "t1",
                    "tournament_name": "Fixture Open",
                    "tour": "ATP",
                    "surface": "Hard",
                    "round": "QF",
                    "is_live": True,
                }
            ],
            "raw_live_matches": [
                {
                    "match_id": "m1",
                    "tournament_id": "t1",
                    "tour": "ATP",
                    "surface": "Hard",
                    "round": "QF",
                    "player_a_id": "player_a",
                    "player_b_id": "player_b",
                    "sets_a": 1,
                    "sets_b": 0,
                    "games_a": 3,
                    "games_b": 2,
                    "set_score": "6-4",
                    "game_score": "30-15",
                    "status": "live",
                }
            ],
            "raw_game_states": [
                {
                    "match_id": "m1",
                    "set_no": 2,
                    "game_no": 6,
                    "server": "player_a",
                    "returner": "player_b",
                    "points_in_game": 4,
                    "server_points_won": 3,
                    "aces": 1,
                    "double_faults": 0,
                    "break_points_faced": 1,
                    "break_points_saved": 1,
                    "last_score_state": "30-15",
                }
            ],
            "raw_point_events": [
                {
                    "match_id": "m1",
                    "point_id": 1,
                    "server": "player_a",
                    "returner": "player_b",
                    "winner": "player_a",
                    "server_won_point": 1,
                    "first_serve_in": 1,
                    "is_ace": 0,
                    "is_double_fault": 0,
                    "break_point_server": 0,
                    "break_point_saved_by_server": 0,
                    "set_no": 2,
                    "game_no": 6,
                    "score_state": "15-0",
                }
            ],
            "raw_historical_player_matches": [
                {
                    "match_date": "2026-03-18",
                    "player_id": "player_a",
                    "opponent_id": "player_b",
                    "tour": "ATP",
                    "surface": "Hard",
                    "won": 1,
                    "aces": 8,
                    "double_faults": 2,
                    "first_serve_pct": 0.64,
                }
            ],
            "raw_head_to_head": [
                {
                    "tour": "ATP",
                    "player_left_id": "player_a",
                    "player_right_id": "player_b",
                    "matches_played": 3,
                    "player_left_wins": 2,
                    "player_right_wins": 1,
                    "surface_focus": "Hard",
                }
            ],
        },
    }

    def fake_run(command, cwd, capture_output, text, check):  # noqa: ANN001
        out_index = command.index("--out") + 1
        out_path = Path(command[out_index])
        out_path.write_text(json.dumps(payload), encoding="utf-8")
        assert cwd == str(workspace_dir)
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("subprocess.run", fake_run)

    provider = TypeScriptSofascoreDataSource(
        settings=ProviderSettings(
            enabled=True,
            workspace_dir=str(workspace_dir),
            npm_command="npm",
            npm_script="scrape",
            fixture_mode=True,
            fixture_dir="tests/fixtures",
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

    assert result.error_count == 0
    assert result.tables["raw_live_matches"]["match_id"].tolist() == ["m1"]
    assert result.metadata["fixture_mode"] is True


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
