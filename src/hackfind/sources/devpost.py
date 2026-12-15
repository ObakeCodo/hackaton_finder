"""Devpost adapter: reads the public listing JSON, one page at a time."""

from __future__ import annotations

import re
import time
from calendar import monthrange
from datetime import datetime, timezone
from typing import Callable

import httpx

from hackfind import config
from hackfind.countries import COUNTRY_NAMES
from hackfind.sources.base import RawEvent

LISTING_URL = "https://devpost.com/api/hackathons"
_MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], start=1)}
_DATE_RE = re.compile(
    r"(?P<m1>[A-Za-z]{3})\s+(?P<d1>\d{1,2})\s*-\s*(?:(?P<m2>[A-Za-z]{3})\s+)?(?P<d2>\d{1,2}),\s*(?P<y>\d{4})"
)
_NAME_TO_CODE = {name.lower(): code for code, name in COUNTRY_NAMES.items()}


def _parse_period(text: str) -> tuple[datetime, datetime] | None:
    """Parse 'Feb 10 - Feb 14, 2027' (or 'Nov 05 - 09, 2025') into UTC start and end-of-day."""
    m = _DATE_RE.search(text or "")
    if not m:
        return None
    y = int(m["y"])
    m1 = _MONTHS.get(m["m1"].title())
    m2 = _MONTHS.get((m["m2"] or m["m1"]).title())
    if not m1 or not m2:
        return None
    start = datetime(y, m1, int(m["d1"]), tzinfo=timezone.utc)
    end_day = int(m["d2"])
    last = monthrange(y, m2)[1]
    end = datetime(y, m2, min(end_day, last), 23, 59, 59, tzinfo=timezone.utc)
    return start, end


def _country_from_location(location: str) -> str | None:
    tail = location.split(",")[-1].strip().lower()
    return _NAME_TO_CODE.get(tail)


def _prize_text(item: dict) -> str | None:
    """Live Devpost gives prize_amount as markup, e.g. '$<span ...>120,000</span>'."""
    raw = item.get("prize_amount") or item.get("prizeText") or ""
    text = re.sub(r"<[^>]+>", "", raw).strip()
    return text or None


def _to_raw_event(item: dict) -> RawEvent | None:
    if not item.get("id") or not item.get("url"):
        return None
    period = _parse_period(item.get("submission_period_dates", ""))
    if period is None:
        return None  # cannot place the event without a date
    start, end = period
    displayed = item.get("displayed_location") or {}
    location = (displayed.get("location") or item.get("location") or "").strip()
    is_online = location.lower() == "online"
    return RawEvent(
        source="devpost",
        source_id=str(item["id"]),
        title=(item.get("title") or "").strip(),
        url=item["url"],
        start_at=start,
        end_at=end,
        timezone_name="UTC",  # Devpost listings give no timezone; see plan ruling
        format="online" if is_online else "in_person",
        venue_text=None,
        city_text=None if is_online else location or None,
        country_code=None if is_online else _country_from_location(location),
        registration_deadline=end,  # submission end used as the deadline proxy
        prize_text=_prize_text(item),
        tags=[],
    )


def _total_pages(meta: dict) -> int:
    """Live Devpost meta gives total_count and per_page; older shapes gave total_pages."""
    if meta.get("total_pages") is not None:
        return int(meta["total_pages"])
    per_page = int(meta.get("per_page") or 0)
    total = int(meta.get("total_count") or 0)
    return -(-total // per_page) if per_page else 1


class DevpostAdapter:
    name = "devpost"

    def __init__(
        self,
        statuses: tuple[str, ...] = ("open", "upcoming"),
        page_delay_s: float = 2.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._statuses = statuses
        self._page_delay = page_delay_s
        self._sleep = sleep

    def fetch(self, client: httpx.Client) -> list[RawEvent]:
        events: list[RawEvent] = []
        for status in self._statuses:
            page = 1
            while True:
                resp = client.get(
                    LISTING_URL,
                    params={"status": status, "page": page},
                    headers={"User-Agent": config.USER_AGENT},
                )
                resp.raise_for_status()
                data = resp.json()
                for item in data.get("hackathons", []):
                    event = _to_raw_event(item)
                    if event is not None:
                        events.append(event)
                total_pages = _total_pages(data.get("meta") or {})
                if page >= total_pages:
                    break
                page += 1
                if self._page_delay:
                    self._sleep(self._page_delay)
        return events
