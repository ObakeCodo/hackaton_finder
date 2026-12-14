"""Shared shape every source adapter emits."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol

import httpx


@dataclass(frozen=True)
class RawEvent:
    source: str
    source_id: str
    title: str
    url: str
    start_at: datetime  # timezone-aware
    end_at: datetime | None
    timezone_name: str  # IANA
    format: Literal["online", "in_person", "hybrid"]
    venue_text: str | None
    city_text: str | None
    country_code: str | None  # ISO alpha-2 when the source gives it
    registration_deadline: datetime | None
    prize_text: str | None
    tags: list[str] = field(default_factory=list)


class SourceAdapter(Protocol):
    name: str

    def fetch(self, client: httpx.Client) -> list[RawEvent]: ...
