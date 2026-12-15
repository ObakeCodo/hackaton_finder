"""HTTP API for the dashboard, plus static serving of the built frontend."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable, Literal, Sequence

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from hackfind import config
from hackfind.countries import country_name
from hackfind.db import get_session
from hackfind.geo import Geocoder
from hackfind.ingest import run_refresh
from hackfind.models import Event, HomeLocation, SourceRun
from hackfind.query import list_events
from hackfind.sources.base import SourceAdapter
from hackfind.sources.devpost import DevpostAdapter

DEFAULT_HOME = {"display_name": "Bucharest, Romania", "country_code": "RO", "lat": 44.4268, "lng": 26.1025}
STATIC_DIR = Path(__file__).parent / "static"


class HomeBody(BaseModel):
    query: str
    country: str | None = None


def _ensure_home(session: Session) -> HomeLocation:
    home = session.get(HomeLocation, 1)
    if home is None:
        home = HomeLocation(id=1, **DEFAULT_HOME)
        session.add(home)
        session.commit()
    return home


def _view_json(view) -> dict:
    data = asdict(view)
    data["start_local"] = view.start_local.isoformat()
    return data


def _iso_utc(naive: datetime) -> str:
    """Stored times are naive UTC; send them with an offset so browsers convert them."""
    return naive.replace(tzinfo=timezone.utc).isoformat()


def _latest_failures(session: Session) -> list[dict]:
    latest: dict[str, SourceRun] = {}
    for run in session.query(SourceRun).order_by(SourceRun.ran_at).all():
        latest[run.source] = run
    return [
        {"source": r.source, "ran_at": _iso_utc(r.ran_at), "error": r.error}
        for r in latest.values() if not r.ok
    ]


def _last_refreshed(session: Session) -> str | None:
    value = session.query(func.max(SourceRun.ran_at)).scalar()
    return _iso_utc(value) if value else None


def create_app(
    *,
    db_path: Path | None = None,
    adapters: Sequence[SourceAdapter] | None = None,
    http_client: httpx.Client | None = None,
    geocoder_factory: Callable[[Session, httpx.Client], Geocoder] | None = None,
    static_dir: Path | None = STATIC_DIR,
) -> FastAPI:
    app = FastAPI(title="Hackathon Finder")
    http = http_client or httpx.Client(timeout=20.0)
    sources = list(adapters) if adapters is not None else [DevpostAdapter()]
    make_geo = geocoder_factory or (lambda session, client: Geocoder(session, client))

    def session() -> Session:
        return get_session(db_path)

    @app.get("/api/events")
    def events(
        scope: Literal["city", "region", "country"] = Query("region"),
        country: str | None = None,
        online: bool = True,
        include_closed: bool = False,
    ):
        s = session()
        home = _ensure_home(s)
        views = list_events(
            s, scope, home, country.upper() if country else None, online,
            today=date.today(), now=datetime.now(timezone.utc), include_closed=include_closed,
        )
        radius = {"city": config.CITY_RADIUS_KM, "region": config.REGION_RADIUS_KM}.get(scope)
        return {
            "events": [_view_json(v) for v in views],
            "scope": scope,
            "radius_km": radius,
            "failed_sources": _latest_failures(s),
            "last_refreshed": _last_refreshed(s),
        }

    @app.get("/api/countries")
    def countries():
        s = session()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        rows = (
            s.query(Event.country_code, func.count(Event.id))
            .filter(Event.country_code.isnot(None), Event.start_at > now)
            .group_by(Event.country_code).all()
        )
        return {"countries": [
            {"code": code, "name": country_name(code) or code, "count": n}
            for code, n in sorted(rows)
        ]}

    @app.get("/api/home")
    def get_home():
        home = _ensure_home(session())
        return {"display_name": home.display_name, "country_code": home.country_code,
                "lat": home.lat, "lng": home.lng}

    @app.put("/api/home")
    def put_home(body: HomeBody):
        s = session()
        geo = make_geo(s, http).geocode(body.query, body.country)
        if geo is None:
            raise HTTPException(status_code=422, detail=f'Could not find "{body.query}". Try another spelling.')
        home = _ensure_home(s)
        home.display_name, home.country_code = geo.display_name, geo.country_code
        home.lat, home.lng = geo.lat, geo.lng
        s.commit()
        return {"display_name": home.display_name, "country_code": home.country_code,
                "lat": home.lat, "lng": home.lng}

    @app.post("/api/refresh")
    def refresh():
        s = session()
        report = run_refresh(s, sources, make_geo(s, http), http)
        return {"sources": [
            {"source": r.source, "ok": r.ok, "count": r.count, "error": r.error,
             "ran_at": _iso_utc(r.ran_at)} for r in report.sources
        ]}

    if static_dir is not None and static_dir.is_dir():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app
