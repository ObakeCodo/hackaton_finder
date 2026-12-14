"""Constants and paths shared across the app."""

from __future__ import annotations

import os
from pathlib import Path

CITY_RADIUS_KM: float = 15.0
REGION_RADIUS_KM: float = 100.0
CLOSING_SOON_DAYS: int = 7
DEFAULT_PORT: int = 8765
HOST: str = "127.0.0.1"
USER_AGENT: str = "hackfind/0.1 (personal local hackathon finder)"


def data_dir(base: Path | None = None) -> Path:
    """Return the app data directory, creating it if needed.

    ``base`` overrides the platform data root (used by tests). Defaults to
    ``$XDG_DATA_HOME`` or ``~/.local/share``.
    """
    if base is None:
        root = os.environ.get("XDG_DATA_HOME")
        base = Path(root) if root else Path.home() / ".local" / "share"
    path = Path(base) / "hackfind"
    path.mkdir(parents=True, exist_ok=True)
    return path
