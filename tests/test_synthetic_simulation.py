from __future__ import annotations

from pathlib import Path

from tennis_analytics.compute.synthetic import build_synthetic_simulation_bundle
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


def test_synthetic_bundle_builds_cleanly_on_cpu(tmp_path: Path) -> None:
    config = _config(tmp_path)
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    bundle = build_synthetic_simulation_bundle(
        num_players=16,
        num_matches=8,
        seed=123,
        draws=500,
        requested_backend="cpu_numpy",
        diagnostics=diagnostics,
    )

    assert "synthetic_player_profiles" in bundle
    assert "synthetic_match_inputs" in bundle
    assert "synthetic_match_results" in bundle
    assert "synthetic_backend_summary" in bundle
    assert "synthetic_summary_statistics" in bundle

    results = bundle["synthetic_match_results"]
    assert results["player_a_win_probability"].between(0, 1).all()
    assert results["player_b_win_probability"].between(0, 1).all()
    assert (results["compute_backend"] == "cpu_numpy").all()


def test_synthetic_bundle_requested_on_optional_apple_backend_falls_back_cleanly(
    tmp_path: Path,
) -> None:
    config = _config(tmp_path)
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    bundle = build_synthetic_simulation_bundle(
        num_players=12,
        num_matches=6,
        seed=321,
        draws=250,
        requested_backend="apple_metal_mlx",
        diagnostics=diagnostics,
    )

    results = bundle["synthetic_match_results"]
    backend_summary = bundle["synthetic_backend_summary"]

    assert results["player_a_win_probability"].between(0, 1).all()
    assert backend_summary["selected_backend"].iloc[0] in {"apple_metal_mlx", "cpu_numpy"}