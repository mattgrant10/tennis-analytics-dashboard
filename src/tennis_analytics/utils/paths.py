from __future__ import annotations

from pathlib import Path


DATA_DIRS = [
    "data/raw",
    "data/interim",
    "data/processed",
    "data/cache",
]


def ensure_data_directories(repo_root: Path) -> None:
    for relative in DATA_DIRS:
        (repo_root / relative).mkdir(parents=True, exist_ok=True)
