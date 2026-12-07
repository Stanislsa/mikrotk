from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from app.core.config import settings


class LoginRateLimiter:
    """Process-local sliding window. Use shared storage before multi-worker deployment."""

    def __init__(self) -> None:
        self._events: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def is_limited(self, ip: str, identity: str, now: float | None = None) -> bool:
        moment = now if now is not None else time.monotonic()
        cutoff = moment - settings.login_rate_window_seconds
        identity_key = ("identity", f"{ip}:{identity.casefold()}")
        ip_key = ("ip", ip)
        with self._lock:
            self._trim(cutoff)
            return (
                len(self._events[identity_key]) >= settings.login_attempts_per_identity
                or len(self._events[ip_key]) >= settings.login_attempts_per_ip
            )

    def record_failure(self, ip: str, identity: str, now: float | None = None) -> None:
        moment = now if now is not None else time.monotonic()
        identity_key = ("identity", f"{ip}:{identity.casefold()}")
        ip_key = ("ip", ip)
        with self._lock:
            self._events[identity_key].append(moment)
            self._events[ip_key].append(moment)
            self._trim(moment - settings.login_rate_window_seconds)
            if len(self._events) > 10000:
                oldest = sorted(self._events, key=lambda key: self._events[key][-1] if self._events[key] else 0)
                for key in oldest[: len(self._events) - 8000]:
                    self._events.pop(key, None)

    def clear_identity(self, ip: str, identity: str) -> None:
        with self._lock:
            self._events.pop(("identity", f"{ip}:{identity.casefold()}"), None)

    def _trim(self, cutoff: float) -> None:
        for key in list(self._events):
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if not events:
                self._events.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


login_rate_limiter = LoginRateLimiter()
