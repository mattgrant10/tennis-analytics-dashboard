from __future__ import annotations

import argparse
import os
import subprocess
import sys

from tennis_analytics.compute.synthetic import build_synthetic_simulation_bundle
from tennis_analytics.pipeline import run_pipeline
from tennis_analytics.utils.config import ProductMode, load_app_config
from tennis_analytics.utils.diagnostics import DiagnosticsCollector
from tennis_analytics.utils.logging import configure_logging, log_stage
from tennis_analytics.utils.progress import PipelineProgress


def _project_tree() -> str:
    paths = [
        "README.md",
        "pyproject.toml",
        "requirements/",
        "config/",
        "data/",
        "src/",
        "dashboard/",
        "tests/",
        "docs/",
    ]
    return "\n".join(f"- {path}" for path in paths)


def cmd_check(mode: ProductMode) -> int:
    config = load_app_config(product_mode=mode)
    logger = configure_logging(config)

    log_stage(
        logger,
        "check",
        "Configuration loaded successfully.",
        mode=config.app.product_mode,
        dashboard_framework=config.app.dashboard.framework,
        diagnostics_level=config.active_mode.diagnostics_level,
    )
    print("Configuration check passed.")
    print(f"mode={config.app.product_mode}")
    print(f"framework={config.app.dashboard.framework}")
    print(f"host={config.app.dashboard.host}")
    print(f"port={config.app.dashboard.port}")
    return 0


def cmd_run_pipeline(mode: ProductMode) -> int:
    config = load_app_config(product_mode=mode)
    logger = configure_logging(config)

    artifacts = run_pipeline(
        config,
        logger,
        provider_name=os.getenv("TENNIS_ANALYTICS_SOURCE_PROVIDER"),
    )

    print("\nPipeline completed. Final tables:")
    for name, df in artifacts.tables.items():
        print(f"  - {name}: rows={df.shape[0]}, cols={df.shape[1]}")

    print("\nDiagnostics summary:")
    print(artifacts.diagnostics.summary_frame().to_string(index=False))
    return 0


def cmd_run_dashboard(mode: ProductMode) -> int:
    env = os.environ.copy()
    env["TENNIS_ANALYTICS_MODE"] = mode

    print(f"Launching dashboard in mode={mode}")
    return subprocess.call([sys.executable, "dashboard/app.py"], env=env)


def cmd_test(mode: ProductMode) -> int:
    env = os.environ.copy()
    env["TENNIS_ANALYTICS_MODE"] = mode
    return subprocess.call([sys.executable, "-m", "pytest", "-q"], env=env)


def cmd_run_synthetic(
    mode: ProductMode,
    *,
    backend: str,
    players: int,
    matches: int,
    draws: int,
    seed: int,
) -> int:
    config = load_app_config(product_mode=mode)
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    with PipelineProgress(
        total=4,
        description="Synthetic Monte Carlo harness",
        enabled=config.active_mode.show_progress,
    ) as progress:
        progress.step("Generating synthetic players and synthetic matches")
        bundle = build_synthetic_simulation_bundle(
            num_players=players,
            num_matches=matches,
            seed=seed,
            draws=draws,
            requested_backend=None if backend == "auto" else backend,
            diagnostics=diagnostics,
        )

        progress.step("Capturing synthetic tables")
        for name, df in bundle.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="synthetic",
                operation="run_synthetic_harness",
                notes=(
                    "Synthetic Monte Carlo smoke-test output. "
                    "In test mode this prints head/tail for each table."
                ),
            )

        progress.step("Printing synthetic summary")
        print("\nSynthetic harness completed. Final tables:")
        for name, df in bundle.items():
            print(f"  - {name}: rows={df.shape[0]}, cols={df.shape[1]}")

        print("\nSynthetic backend summary:")
        print(bundle["synthetic_backend_summary"].to_string(index=False))

        progress.step("Synthetic run complete")

    return 0


def cmd_tree() -> int:
    print(_project_tree())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Developer CLI for the tennis analytics dashboard."
    )
    parser.add_argument(
        "--mode",
        choices=["dev", "test", "prod"],
        default=os.getenv("TENNIS_ANALYTICS_MODE", "dev"),
        help="Runtime product mode.",
    )
    parser.add_argument(
        "--source-provider",
        choices=["mock", "web_scrape", "typescript_scrape"],
        default=os.getenv("TENNIS_ANALYTICS_SOURCE_PROVIDER"),
        help="Override the configured ingestion provider.",
    )
    parser.add_argument(
        "--fixture-mode",
        action="store_true",
        help="Force fixture mode for the TypeScript SofaScore scraper.",
    )
    parser.add_argument(
        "--browser-mode",
        action="store_true",
        help="Enable browser-assisted mode for the TypeScript SofaScore scraper.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("check")
    subparsers.add_parser("run-pipeline")
    subparsers.add_parser("run-dashboard")
    subparsers.add_parser("test")
    subparsers.add_parser("tree")

    synthetic_parser = subparsers.add_parser("run-synthetic")
    synthetic_parser.add_argument(
        "--backend",
        choices=["auto", "cpu_numpy", "apple_metal_mlx"],
        default="auto",
        help="Requested compute backend for synthetic Monte Carlo runs.",
    )
    synthetic_parser.add_argument(
        "--players",
        type=int,
        default=24,
        help="Number of synthetic player profiles to generate.",
    )
    synthetic_parser.add_argument(
        "--matches",
        type=int,
        default=12,
        help="Number of synthetic matches to simulate.",
    )
    synthetic_parser.add_argument(
        "--draws",
        type=int,
        default=5000,
        help="Monte Carlo draws per synthetic run.",
    )
    synthetic_parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for synthetic generation and simulation.",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    mode: ProductMode = args.mode

    if args.source_provider:
        os.environ["TENNIS_ANALYTICS_SOURCE_PROVIDER"] = args.source_provider
    if args.fixture_mode:
        os.environ["TENNIS_ANALYTICS_TS_FIXTURE_MODE"] = "1"
    if args.browser_mode:
        os.environ["TENNIS_ANALYTICS_TS_BROWSER_MODE"] = "1"

    if args.command == "check":
        return cmd_check(mode)
    if args.command == "run-pipeline":
        return cmd_run_pipeline(mode)
    if args.command == "run-dashboard":
        return cmd_run_dashboard(mode)
    if args.command == "test":
        return cmd_test(mode)
    if args.command == "run-synthetic":
        return cmd_run_synthetic(
            mode,
            backend=args.backend,
            players=args.players,
            matches=args.matches,
            draws=args.draws,
            seed=args.seed,
        )
    if args.command == "tree":
        return cmd_tree()

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
