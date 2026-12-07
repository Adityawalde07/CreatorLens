"""CLI helper to seed synthetic demo data (explicitly flagged provenance='demo')."""

from __future__ import annotations

from app.modules.ingestion.demo_data import seed_default_demo_user


def main() -> None:
    user_id = seed_default_demo_user()
    print(f"Seeded demo creator account (demo@creatorlens.local, id={user_id}) [Demo data].")


if __name__ == "__main__":
    main()
