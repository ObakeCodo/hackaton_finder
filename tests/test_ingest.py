from datetime import datetime, timezone

import httpx

from hackfind.db import get_session
from hackfind.ingest import run_refresh
from hackfind.models import Event, SourceRun
from hackfind.sources.base import RawEvent

START = datetime(2027, 2, 10, tzinfo=timezone.utc)


def _raw(source="devpost", source_id="1", url="https://x.devpost.com/", city="Bucharest",
         cc="RO", fmt="in_person"):
    return RawEvent(source=source, source_id=source_id, title="Hack", url=url, start_at=START,
                    end_at=None, timezone_name="UTC", format=fmt, venue_text=None,
                    city_text=city, country_code=cc, registration_deadline=None,
                    prize_text=None, tags=[])


class FakeAdapter:
    def __init__(self, name, events=None, error=None):
        self.name = name
        self._events = events or []
        self._error = error

    def fetch(self, client):
        if self._error:
            raise self._error
        return list(self._events)


class FakeGeo:
    def __init__(self, result=None):
        self.result = result
        self.calls = []

    def geocode(self, query, country_code):
        self.calls.append(query)
        return self.result


def test_failing_source_does_not_stop_others_and_is_recorded(tmp_path):  # [RF 2]
    session = get_session(tmp_path / "i.db")
    good = FakeAdapter("devpost", [_raw()])
    bad = FakeAdapter("luma", error=RuntimeError("markup changed"))
    report = run_refresh(session, [bad, good], FakeGeo(), httpx.Client())
    assert session.query(Event).count() == 1
    luma_run = session.query(SourceRun).filter_by(source="luma").one()
    assert luma_run.ok is False and "markup changed" in luma_run.error
    by_name = {r.source: r for r in report.sources}
    assert by_name["luma"].ok is False and by_name["devpost"].ok is True


def test_same_normalised_url_from_two_sources_is_stored_once(tmp_path):  # [RF 4]
    session = get_session(tmp_path / "i.db")
    a = FakeAdapter("devpost", [_raw("devpost", "1", "https://Hack.example.com/event/?utm=x")])
    b = FakeAdapter("luma", [_raw("luma", "zz", "https://hack.example.com/event")])
    run_refresh(session, [a, b], FakeGeo(), httpx.Client())
    rows = session.query(Event).all()
    assert len(rows) == 1
    assert rows[0].source == "devpost"
    assert "luma" in rows[0].also_sources_json


def test_in_person_without_coordinates_is_geocoded(tmp_path):  # [RF 3]
    session = get_session(tmp_path / "i.db")
    geo = FakeGeo(result=type("G", (), {"lat": 44.43, "lng": 26.10, "country_code": "RO"})())
    run_refresh(session, [FakeAdapter("devpost", [_raw()])], geo, httpx.Client())
    row = session.query(Event).one()
    assert row.lat == 44.43 and row.lng == 26.10


def test_failed_geocode_stores_event_without_coordinates(tmp_path):  # [RF 3]
    session = get_session(tmp_path / "i.db")
    run_refresh(session, [FakeAdapter("devpost", [_raw(city="Nowhereville")])], FakeGeo(None), httpx.Client())
    row = session.query(Event).one()
    assert row.lat is None and row.lng is None


def test_rerun_updates_existing_row_instead_of_duplicating(tmp_path):
    session = get_session(tmp_path / "i.db")
    run_refresh(session, [FakeAdapter("devpost", [_raw(url="https://a.example.com/")])], FakeGeo(), httpx.Client())
    run_refresh(session, [FakeAdapter("devpost", [_raw(url="https://a.example.com/")])], FakeGeo(), httpx.Client())
    assert session.query(Event).count() == 1
