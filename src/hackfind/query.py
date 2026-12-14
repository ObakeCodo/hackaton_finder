"""Read side: which events to show for a scope, with status and local times."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from hackfind import config
from hackfind.geo import haversine_km
from hackfind.models import Event, HomeLocation
from hackfind.status import RegistrationStatus, registration_status

Scope = Literal["city", "region", "country"]


@dataclass(frozen=True)
class EventView:
    id: int
    title: str
    url: str
    sources: list[str]
    start_local: datetime
    timezone_name: str
    days_until_start: int
    format: str
    venue_text: str | None
    city_text: str | None
    country_code: str | None
    distance_km: float | None
    registration_status: RegistrationStatus
    days_to_register: int | None
    prize_text: str | None


def _utc(naive: datetime | None) -> datetime | None:
    return None if naive is None else naive.replace(tzinfo=timezone.utc)


def _home_city(home: HomeLocation) -> str:
    return home.display_name.split(",")[0].strip().lower()


def _in_scope(row: Event, scope: Scope, home: HomeLocation, country_code: str | None) -> tuple[bool, float | None]:
    """Return (included, distance_km) for a non-online event."""
    if scope == "country":
        if country_code is not None and row.country_code != country_code:
            return False, None
        dist = haversine_km(home.lat, home.lng, row.lat, row.lng) if row.lat is not None else None
        return True, dist

    radius = config.CITY_RADIUS_KM if scope == "city" else config.REGION_RADIUS_KM
    if row.lat is None or row.lng is None:
        # No coordinates: only events whose city text is the home city are kept.
        same_city = (row.city_text or "").strip().lower() == _home_city(home)
        return same_city, None
    dist = haversine_km(home.lat, home.lng, row.lat, row.lng)
    return dist <= radius, dist


def list_events(
    session: Session,
    scope: Scope,
    home: HomeLocation,
    country_code: str | None,
    include_online: bool,
    today: date,
    now: datetime,
    include_closed: bool = False,
) -> list[EventView]:
    """Events for the scope, upcoming only, ordered open-first then by start time.

    ``now`` is timezone-aware. Stored times are naive UTC.
    """
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)  # naive input is treated as UTC, never local time
    now_utc = now.astimezone(timezone.utc)
    rows = session.query(Event).filter(Event.start_at > now_utc.replace(tzinfo=None)).all()

    views: list[tuple[int, datetime, EventView]] = []
    for row in rows:
        if row.format == "online":
            if not include_online:
                continue
            dist = None
        else:
            keep, dist = _in_scope(row, scope, home, country_code)
            if not keep:
                continue

        deadline = _utc(row.registration_deadline)
        status = registration_status(deadline, now_utc)
        if status == "closed" and not include_closed:
            continue

        start = _utc(row.start_at)
        local_tz = ZoneInfo(row.timezone_name)
        days_to_register = None
        if deadline is not None:
            days_to_register = max(0, (deadline - now_utc).days)

        view = EventView(
            id=row.id,
            title=row.title,
            url=row.url,
            sources=[row.source, *_also(row)],
            start_local=start.astimezone(local_tz),
            timezone_name=row.timezone_name,
            days_until_start=(start.date() - today).days,
            format=row.format,
            venue_text=row.venue_text,
            city_text=row.city_text,
            country_code=row.country_code,
            distance_km=dist,
            registration_status=status,
            days_to_register=days_to_register,
            prize_text=row.prize_text,
        )
        group = 0 if status in ("open", "closing_soon") else 1
        views.append((group, start, view))

    views.sort(key=lambda t: (t[0], t[1]))
    return [v for _, _, v in views]


def _also(row: Event) -> list[str]:
    import json

    return json.loads(row.also_sources_json or "[]")
