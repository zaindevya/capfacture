"""Shared pytest fixtures: keep unit tests deterministic and rate-limit free by default."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from app.config import settings
from app.core.rate_limit import rate_limiter


@pytest.fixture(autouse=True)
def _disable_rate_limiting(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Rate limiting is off in tests unless a test opts in via ``settings.rate_limit_enabled``."""
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    rate_limiter.reset()
    yield
    rate_limiter.reset()
