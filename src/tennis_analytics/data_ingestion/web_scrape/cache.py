from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from tennis_analytics.data_ingestion.web_scrape.models import ScrapeResponse


class FileResponseCache:
    def __init__(self, root_dir: str | Path, ttl_seconds: int = 120) -> None:
        self.root_dir = Path(root_dir)
        self.ttl_seconds = max(int(ttl_seconds), 1)
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _digest(self, url: str, kind: str) -> str:
        payload = f"{kind}::{url}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def _meta_path(self, url: str, kind: str) -> Path:
        return self.root_dir / f"{self._digest(url, kind)}.json"

    def _payload_path(self, url: str, kind: str, extension: str) -> Path:
        return self.root_dir / f"{self._digest(url, kind)}.{extension}"

    def _is_fresh(self, timestamp: float) -> bool:
        return (time.time() - timestamp) <= self.ttl_seconds

    def get_text(self, url: str) -> ScrapeResponse | None:
        meta_path = self._meta_path(url, "text")
        payload_path = self._payload_path(url, "text", "txt")
        if not meta_path.exists() or not payload_path.exists():
            return None

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if not self._is_fresh(meta["stored_at"]):
            return None

        return ScrapeResponse(
            url=url,
            status_code=int(meta["status_code"]),
            content_type=meta.get("content_type"),
            fetched_at=meta["fetched_at"],
            text=payload_path.read_text(encoding="utf-8"),
            from_cache=True,
        )

    def set_text(self, response: ScrapeResponse) -> None:
        meta_path = self._meta_path(response.url, "text")
        payload_path = self._payload_path(response.url, "text", "txt")

        payload_path.write_text(response.text or "", encoding="utf-8")
        meta_path.write_text(
            json.dumps(
                {
                    "url": response.url,
                    "status_code": response.status_code,
                    "content_type": response.content_type,
                    "fetched_at": response.fetched_at,
                    "stored_at": time.time(),
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def get_bytes(self, url: str) -> ScrapeResponse | None:
        meta_path = self._meta_path(url, "bytes")
        payload_path = self._payload_path(url, "bytes", "bin")
        if not meta_path.exists() or not payload_path.exists():
            return None

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if not self._is_fresh(meta["stored_at"]):
            return None

        return ScrapeResponse(
            url=url,
            status_code=int(meta["status_code"]),
            content_type=meta.get("content_type"),
            fetched_at=meta["fetched_at"],
            content=payload_path.read_bytes(),
            from_cache=True,
        )

    def set_bytes(self, response: ScrapeResponse) -> None:
        meta_path = self._meta_path(response.url, "bytes")
        payload_path = self._payload_path(response.url, "bytes", "bin")

        payload_path.write_bytes(response.content or b"")
        meta_path.write_text(
            json.dumps(
                {
                    "url": response.url,
                    "status_code": response.status_code,
                    "content_type": response.content_type,
                    "fetched_at": response.fetched_at,
                    "stored_at": time.time(),
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )