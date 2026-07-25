from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> None:
    try:
        from alembic import command
        from alembic.config import Config
    except ImportError:
        import app.models  # noqa: F401
        from app.database import Base, engine

        Base.metadata.create_all(bind=engine)
        return

    config = Config(str(ROOT / "alembic.ini"))
    command.upgrade(config, "head")


if __name__ == "__main__":
    main()
