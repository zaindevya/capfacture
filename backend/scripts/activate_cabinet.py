"""Local-only CLI helper to activate a Cabinet Pack in Postgres during R&D.

Usage:
    cd backend && uv run python scripts/activate_cabinet.py --email cabinet@exemple.fr
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.config import settings
from app.db.models import User, Workspace
from app.db.session import async_session_factory


async def _activate(email: str, name: str | None, months: int) -> None:
    if settings.app_env.lower() == "production":
        raise SystemExit("Refusé : ce script est strictement réservé au développement local.")

    normalized = email.strip().lower()
    async with async_session_factory() as db:
        user = (await db.execute(select(User).where(User.email == normalized))).scalar_one_or_none()
        if user is None:
            local_part = normalized.split("@", 1)[0][:40] or "Cabinet"
            workspace = Workspace(
                name=name or f"Cabinet {local_part}",
                pass_tier="CABINET",
                expires_at=datetime.now(UTC) + timedelta(days=30 * months),
            )
            db.add(workspace)
            await db.flush()
            user = User(workspace_id=workspace.id, email=normalized)
            db.add(user)
        else:
            workspace = await db.get(Workspace, user.workspace_id)
            assert workspace is not None
            if name:
                workspace.name = name
            workspace.pass_tier = "CABINET"
            workspace.expires_at = datetime.now(UTC) + timedelta(days=30 * months)

        await db.commit()
        print(
            f"Pack Cabinet activé pour {normalized} "
            f"(workspace={workspace.id}, expire={workspace.expires_at.isoformat()})."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Activer un Pack Cabinet localement.")
    parser.add_argument("--email", required=True, help="Adresse e-mail du compte cabinet")
    parser.add_argument("--name", default=None, help="Nom du cabinet (optionnel)")
    parser.add_argument("--months", type=int, default=12, help="Durée en mois (défaut: 12)")
    args = parser.parse_args()
    if args.months <= 0:
        sys.exit("--months doit être supérieur à 0.")
    asyncio.run(_activate(args.email, args.name, args.months))


if __name__ == "__main__":
    main()
