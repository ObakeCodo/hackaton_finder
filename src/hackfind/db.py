"""SQLite engine and session factory."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from hackfind import config
from hackfind.models import Base


def get_session(path: str | Path | None = None) -> Session:
    """Return a new Session bound to the SQLite file at ``path``.

    Defaults to ``<data_dir>/hackfind.db``. Tables are created on first use.
    """
    db_path = Path(path) if path is not None else config.data_dir() / "hackfind.db"
    engine = create_engine(f"sqlite:///{db_path}", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, future=True, expire_on_commit=False)()
