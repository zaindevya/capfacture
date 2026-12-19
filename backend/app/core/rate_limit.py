"""Lightweight in-memory sliding-window rate limiter (per API process).

Caddy is the only trusted reverse proxy: it overwrites ``X-Forwarded-For`` with the real client
address, so the right-most entry is the one appended by our own proxy and cannot be spoofed by
the caller. Counters are per Uvicorn worker, so the effective cap is ``limit x workers``; this is
a deliberate lean-v1 trade-off (no Redis) aimed at abuse, not at precise metering.
"""

from __future__ import annotations

import hashlib
import math
import threading
import time
from collections import deque
from collections.abc import Callable

from fastapi import HTTPException, Request

from app.config import settings

_PRUNE_THRESHOLD = 10_000
_MAX_IDLE_SECONDS = 24 * 3600


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window counter keyed by an arbitrary string."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def reset(self) -> None:
        """Drop every counter (used by tests)."""
        with self._lock:
            self._hits.clear()

    def hit(self, key: str, limit: int, window_seconds: float) -> float | None:
        """Record a hit; return ``None`` if allowed, else seconds until the window frees up."""
        now = self._clock()
        with self._lock:
            if len(self._hits) > _PRUNE_THRESHOLD:
                self._prune(now)
            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= now - window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                return max(1.0, bucket[0] + window_seconds - now)
            bucket.append(now)
            return None

    def _prune(self, now: float) -> None:
        stale = [k for k, v in self._hits.items() if not v or v[-1] < now - _MAX_IDLE_SECONDS]
        for key in stale:
            del self._hits[key]


rate_limiter = SlidingWindowRateLimiter()


def client_ip(request: Request) -> str:
    """Return the client IP as seen by Caddy (right-most X-Forwarded-For), else the socket peer."""
    forwarded = request.headers.get("x-forwarded-for", "")
    parts = [p.strip() for p in forwarded.split(",") if p.strip()]
    if parts:
        return parts[-1]
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(
    scope: str,
    identity: str,
    *,
    limit: int,
    window_seconds: float,
) -> None:
    """Raise HTTP 429 (French message + Retry-After) when ``identity`` exceeds ``limit``."""
    if not settings.rate_limit_enabled or limit <= 0:
        return
    retry_after = rate_limiter.hit(f"{scope}:{identity}", limit, window_seconds)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail=(
                "Trop de requêtes. Veuillez réessayer dans "
                f"{max(1, math.ceil(retry_after / 60))} minute(s)."
            ),
            headers={"Retry-After": str(math.ceil(retry_after))},
        )


def email_identity(email: str) -> str:
    """Hash an e-mail so raw addresses never sit in the limiter's memory."""
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()


def limit_uploads_per_ip(scope: str) -> Callable[[Request], None]:
    """Build a FastAPI dependency enforcing the generic per-IP upload cap for ``scope``."""

    def _dependency(request: Request) -> None:
        enforce_rate_limit(
            scope,
            client_ip(request),
            limit=settings.rate_limit_upload_per_ip,
            window_seconds=settings.rate_limit_window_seconds,
        )

    return _dependency
