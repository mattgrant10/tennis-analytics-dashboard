from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

TargetType = Literal["landing", "tournament", "player", "match", "robots", "sitemap"]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class ScrapeTarget:
    url: str
    target_type: TargetType
    source: str = "seed"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ScrapeResponse:
    url: str
    status_code: int
    content_type: str | None
    fetched_at: str = field(default_factory=_utc_now)
    text: str | None = None
    content: bytes | None = None
    from_cache: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "status_code": self.status_code,
            "content_type": self.content_type,
            "fetched_at": self.fetched_at,
            "from_cache": self.from_cache,
        }