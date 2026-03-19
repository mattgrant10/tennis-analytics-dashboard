from __future__ import annotations

import threading
import time
from urllib.parse import urlparse


class DomainRateLimiter:
    def __init__(self, rate_limit_per_minute: int = 20) -> None:
        self.rate_limit_per_minute = max(rate_limit_per_minute, 1)
        self.min_interval_seconds = 60.0 / float(self.rate_limit_per_minute)
        self._last_seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def acquire(self, url: str) -> None:
        domain = urlparse(url).netloc or "default"
        with self._lock:
            now = time.monotonic()
            last_time = self._last_seen.get(domain)
            if last_time is not None:
                elapsed = now - last_time
                sleep_for = self.min_interval_seconds - elapsed
                if sleep_for > 0:
                    time.sleep(sleep_for)
                    now = time.monotonic()
            self._last_seen[domain] = now