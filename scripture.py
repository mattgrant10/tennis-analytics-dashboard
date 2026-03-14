"""Repository CLI helper.

This file intentionally lives at the repository root so a developer can run
common project commands without guessing module paths or framework entry points.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tennis_analytics.compute.router import describe_backend, resolve_backend
from tennis_analytics.utils.config import load_all_configs
from tennis_analytics.utils.paths import ensure_data_directories


def cmd_check(_: argparse.Namespace) -> int:
    ensure_data_directories(REPO_ROOT)
    configs = load_all_configs(REPO_ROOT)
    backend = resolve_backend(REPO_ROOT)

    payload = {
        "configs_loaded": sorted(configs.keys()),
        "resolved_backend": describe_backend(backend),
        "repo_root": str(REPO_ROOT),
    }
    print(json.dumps(payload, indent=2))
    return 0


def cmd_run_dashboard(args: argparse.Namespace) -> int:
    ensure_data_directories(REPO_ROOT)
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(REPO_ROOT / "dashboard" / "app.py"),
    ]
    if args.browser_server_headless:
        command.extend(["--server.headless", "true"])
    return subprocess.call(command, cwd=REPO_ROOT)


def cmd_tests(_: argparse.Namespace) -> int:
    return subprocess.call([sys.executable, "-m", "pytest", "-q"], cwd=REPO_ROOT)


def cmd_tree(_: argparse.Namespace) -> int:
    for path in sorted(REPO_ROOT.rglob("*")):
        rel = path.relative_to(REPO_ROOT)
        if ".venv" in rel.parts or "__pycache__" in rel.parts:
            continue
        print(rel)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Tennis analytics repository helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="Validate config and compute backend resolution")
    check.set_defaults(func=cmd_check)

    run_dashboard = subparsers.add_parser("run-dashboard", help="Run the local Streamlit dashboard")
    run_dashboard.add_argument("--browser-server-headless", action="store_true")
    run_dashboard.set_defaults(func=cmd_run_dashboard)

    tests = subparsers.add_parser("test", help="Run the test suite")
    tests.set_defaults(func=cmd_tests)

    tree = subparsers.add_parser("tree", help="Print the repository tree")
    tree.set_defaults(func=cmd_tree)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
