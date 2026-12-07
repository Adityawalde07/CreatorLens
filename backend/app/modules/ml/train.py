"""CLI ML training entrypoint documented in docs/build.md."""

from __future__ import annotations

import argparse

from sqlalchemy import select

from app.core.db import get_session_factory
from app.modules.auth.models import User
from app.modules.ml.service import train_user_models


def main() -> None:
    parser = argparse.ArgumentParser(description="Train CreatorLens ML models.")
    parser.add_argument("--task", default="all", help="Task to train (all, views)")
    parser.add_argument("--env", default="local", help="Environment label")
    args = parser.parse_args()

    db = get_session_factory()()
    try:
        users = list(db.scalars(select(User)))
        total_trained = 0
        for u in users:
            res = train_user_models(db, user_id=u.id)
            total_trained += len(res.trained)
        print(
            f"ML training ({args.task}, env={args.env}) finished: {total_trained} models trained."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
