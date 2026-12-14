"""Distance helpers and a cached, rate-limited Nominatim geocoder."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable

import httpx
from sqlalchemy.orm import Session

from hackfind import config
from hackfind.models import GeocodeCache

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometres between two WGS84 points."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


@dataclass(frozen=True)
class GeoResult:
    display_name: str
    country_code: str  # ISO alpha-2, upper case
    lat: float
    lng: float


def _cache_key(query: str, country_code: str | None) -> str:
    return f"{query.strip().lower()}|{(country_code or '').lower()}"


class Geocoder:
    """Resolve a place name to coordinates, caching results in SQLite.

    Requests to Nominatim are spaced by at least ``min_interval_s``. Cache hits
    make no HTTP call and do not touch the throttle.
    """

    def __init__(
        self,
        session: Session,
        http: httpx.Client,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        min_interval_s: float = 1.0,
    ) -> None:
        self._session = session
        self._http = http
        self._clock = clock
        self._sleep = sleep
        self._min_interval = min_interval_s
        self._last_request: float | None = None

    def geocode(self, query: str, country_code: str | None) -> GeoResult | None:
        key = _cache_key(query, country_code)
        cached = self._session.get(GeocodeCache, key)
        if cached is not None:
            return GeoResult(cached.display_name, cached.country_code, cached.lat, cached.lng)

        self._throttle()
        params = {"q": query, "format": "json", "limit": 1, "addressdetails": 1}
        if country_code:
            params["countrycodes"] = country_code.lower()
        response = self._http.get(
            NOMINATIM_URL, params=params, headers={"User-Agent": config.USER_AGENT}
        )
        response.raise_for_status()
        items = response.json()
        if not items:
            return None

        item = items[0]
        result = GeoResult(
            display_name=item["display_name"],
            country_code=item["address"]["country_code"].upper(),
            lat=float(item["lat"]),
            lng=float(item["lon"]),
        )
        self._session.add(
            GeocodeCache(
                query=key,
                display_name=result.display_name,
                country_code=result.country_code,
                lat=result.lat,
                lng=result.lng,
            )
        )
        self._session.commit()
        return result

    def _throttle(self) -> None:
        now = self._clock()
        if self._last_request is not None:
            wait = self._min_interval - (now - self._last_request)
            if wait > 0:
                self._sleep(wait)
        self._last_request = now
