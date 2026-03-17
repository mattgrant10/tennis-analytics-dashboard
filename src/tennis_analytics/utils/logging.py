from __future__ import annotations

import json
import logging
from typing import Any

from rich.logging import RichHandler

from tennis_analytics.utils.config import AppConfig


def configure_logging(config: AppConfig) -> logging.Logger:
    logger = logging.getLogger("tennis_analytics")
    level_name = config.active_mode.log_level.upper()
    level = getattr(logging, level_name, logging.INFO)

    logger.setLevel(level)

    if getattr(logger, "_is_configured", False):
        logger.setLevel(level)
        return logger

    handler = RichHandler(
        rich_tracebacks=True,
        show_path=False,
        markup=False,
    )
    handler.setFormatter(logging.Formatter("%(message)s"))

    logger.handlers.clear()
    logger.addHandler(handler)
    logger.propagate = False

    setattr(logger, "_is_configured", True)

    logger.info(
        "[BOOT] logger configured | mode=%s | level=%s | diagnostics=%s",
        config.app.product_mode,
        level_name,
        config.active_mode.diagnostics_level,
    )
    return logger


def _serialize(value: Any) -> str:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, default=str, ensure_ascii=False)
    return str(value)


def log_stage(logger: logging.Logger, stage: str, message: str, **details: Any) -> None:
    suffix = " | ".join(
        f"{key}={_serialize(value)}"
        for key, value in details.items()
        if value is not None
    )
    logger.info(
        "[%s] %s%s",
        stage.upper(),
        message,
        f" | {suffix}" if suffix else "",
    )