from __future__ import annotations

from pathlib import Path

import requests

from tennis_analytics.data_ingestion.web_scrape.cache import FileResponseCache
from tennis_analytics.data_ingestion.web_scrape.models import ScrapeResponse
from tennis_analytics.data_ingestion.web_scrape.rate_limit import DomainRateLimiter


class WebScrapeClient:
    def __init__(self, settings, cache_root: str | Path = "data/cache/web_scrape") -> None:
        self.settings = settings
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": settings.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.8",
            }
        )
        self.timeout_seconds = int(settings.request_timeout_seconds)
        self.cache = FileResponseCache(
            root_dir=cache_root,
            ttl_seconds=int(settings.cache_ttl_seconds),
        )
        self.rate_limiter = DomainRateLimiter(
            rate_limit_per_minute=int(settings.rate_limit_per_minute)
        )

    def fetch_text(self, url: str, force_refresh: bool = False) -> ScrapeResponse:
        if bool(self.settings.cache_enabled) and not force_refresh:
            cached = self.cache.get_text(url)
            if cached is not None:
                return cached

        self.rate_limiter.acquire(url)
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()

        result = ScrapeResponse(
            url=url,
            status_code=response.status_code,
            content_type=response.headers.get("Content-Type"),
            text=response.text,
            from_cache=False,
        )

        if bool(self.settings.cache_enabled):
            self.cache.set_text(result)

        return result

    def fetch_bytes(self, url: str, force_refresh: bool = False) -> ScrapeResponse:
        if bool(self.settings.cache_enabled) and not force_refresh:
            cached = self.cache.get_bytes(url)
            if cached is not None:
                return cached

        self.rate_limiter.acquire(url)
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()

        result = ScrapeResponse(
            url=url,
            status_code=response.status_code,
            content_type=response.headers.get("Content-Type"),
            content=response.content,
            from_cache=False,
        )

        if bool(self.settings.cache_enabled):
            self.cache.set_bytes(result)

        return result