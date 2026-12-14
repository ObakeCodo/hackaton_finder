"""Run source adapters, normalise and dedupe their events, and record each run."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit

import httpx
from sqlalchemy.orm import Session

from hackfind.models import Event, SourceRun
from hackfind.sources.base import RawEvent, SourceAdapter


def normalise_url(url: str) -> str:
    """Lowercase scheme and host, drop query, fragment and trailing slash."""
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, "", ""))


def _naive_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


@dataclass
class SourceReport:
    source: str
    ok: bool
    count: int
    error: str | None
    ran_at: datetime


@dataclass
class RefreshReport:
    sources: list[SourceReport] = field(default_factory=list)


def _apply(row: Event, raw: RawEvent, now: datetime) -> None:
    row.title = raw.title
    row.url = raw.url
    row.url_key = normalise_url(raw.url)
    row.start_at = _naive_utc(raw.start_at)
    row.end_at = _naive_utc(raw.end_at)
    row.timezone_name = raw.timezone_name
    row.format = raw.format
    row.venue_text = raw.venue_text
    row.city_text = raw.city_text
    row.country_code = raw.country_code
    row.registration_deadline = _naive_utc(raw.registration_deadline)
    row.prize_text = raw.prize_text
    row.tags_json = json.dumps(raw.tags)
    row.fetched_at = _naive_utc(now)


def _upsert(session: Session, raw: RawEvent, geocoder, now: datetime) -> None:
    key = normalise_url(raw.url)
    row = session.query(Event).filter_by(source=raw.source, source_id=raw.source_id).one_or_none()
    if row is None:
        twin = session.query(Event).filter_by(url_key=key).first()
        if twin is not None:
            also = json.loads(twin.also_sources_json or "[]")
            if raw.source != twin.source and raw.source not in also:
                also.append(raw.source)
                twin.also_sources_json = json.dumps(also)
            return
        row = Event(source=raw.source, source_id=raw.source_id)
        session.add(row)
    _apply(row, raw, now)

    if row.format == "in_person" and row.lat is None and row.city_text:
        geo = geocoder.geocode(row.city_text, row.country_code)
        if geo is not None:
            row.lat, row.lng = geo.lat, geo.lng
            row.country_code = row.country_code or geo.country_code


def run_refresh(
    session: Session,
    adapters: Iterable[SourceAdapter],
    geocoder,
    http: httpx.Client,
) -> RefreshReport:
    report = RefreshReport()
    for adapter in adapters:
        now = datetime.now(timezone.utc)
        try:
            raw_events = adapter.fetch(http)
        except Exception as exc:  # any source failure is recorded, never raised
            session.add(SourceRun(source=adapter.name, ran_at=_naive_utc(now), ok=False, count=0, error=str(exc)))
            session.commit()
            report.sources.append(SourceReport(adapter.name, False, 0, str(exc), now))
            continue
        for raw in raw_events:
            _upsert(session, raw, geocoder, now)
        session.add(SourceRun(source=adapter.name, ran_at=_naive_utc(now), ok=True, count=len(raw_events), error=None))
        session.commit()
        report.sources.append(SourceReport(adapter.name, True, len(raw_events), None, now))
    return report
