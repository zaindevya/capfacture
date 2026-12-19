"""One-shot init step: apply the Procrastinate schema idempotently (``python -m``)."""

from __future__ import annotations

import asyncio

from app.worker.app import ensure_procrastinate_schema


def main() -> None:
    """Apply the Procrastinate schema if missing and report the outcome on stdout."""
    applied = asyncio.run(ensure_procrastinate_schema())
    print("procrastinate schema applied" if applied else "procrastinate schema already present")


if __name__ == "__main__":
    main()
