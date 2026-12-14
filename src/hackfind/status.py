"""Registration status derived from a deadline (pure function)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal

from hackfind import config

RegistrationStatus = Literal["open", "closing_soon", "closed", "unknown"]


def registration_status(deadline: datetime | None, now: datetime) -> RegistrationStatus:
    """Classify a registration deadline relative to ``now``.

    ``None`` means the source did not report a deadline, so the status is
    ``unknown`` rather than guessed. A deadline at or before ``now`` is
    ``closed``. Within ``CLOSING_SOON_DAYS`` (inclusive) is ``closing_soon``.
    """
    if deadline is None:
        return "unknown"
    remaining = deadline - now
    if remaining <= timedelta(0):
        return "closed"
    if remaining <= timedelta(days=config.CLOSING_SOON_DAYS):
        return "closing_soon"
    return "open"
