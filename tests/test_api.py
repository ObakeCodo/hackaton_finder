from datetime import datetime, timezone

import httpx
from fastapi.testclient import TestClient

from hackfind.api import create_app
from hackfind.db import get_session
from hackfind.models import Event, SourceRun
from hackfind.sources.base import RawEvent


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

    def geocode(self, query, country_code):
        return self.result


def _client(tmp_path, adapters=None, geo=None):
    app = create_app(
        db_path=tmp_path / "api.db",
        adapters=adapters or [],
        http_client=httpx.Client(),
        geocoder_factory=lambda session, http: geo or FakeGeo(None),
    )
    return TestClient(app)


def test_invalid_scope_is_422(tmp_path):
    client = _client(tmp_path)
    assert client.get("/api/events", params={"scope": "planet"}).status_code == 422


def test_unknown_home_city_is_422_with_message(tmp_path):  # [RF 1]
    client = _client(tmp_path, geo=FakeGeo(None))
    resp = client.put("/api/home", json={"query": "Bucharestt", "country": "RO"})
    assert resp.status_code == 422
    assert "Bucharestt" in resp.json()["detail"]


def test_failed_source_is_listed_in_failed_sources(tmp_path):  # [RF 2]
    adapters = [FakeAdapter("luma", error=RuntimeError("markup changed"))]
    client = _client(tmp_path, adapters=adapters)
    client.post("/api/refresh")
    body = client.get("/api/events", params={"scope": "country", "country": "RO"}).json()
    assert [f["source"] for f in body["failed_sources"]] == ["luma"]
    assert body["failed_sources"][0]["error"] == "markup changed"


def test_country_with_no_events_is_an_empty_list_not_an_error(tmp_path):  # [RF 6]
    client = _client(tmp_path)
    resp = client.get("/api/events", params={"scope": "country", "country": "BG"})
    assert resp.status_code == 200
    assert resp.json()["events"] == []


def test_events_endpoint_returns_serialised_views(tmp_path):
    client = _client(tmp_path)
    session = get_session(tmp_path / "api.db")
    session.add(Event(
        source="devpost", source_id="1", title="Hack One", url="https://one.example.com/",
        url_key="https://one.example.com", start_at=datetime(2027, 2, 10, 9, 0),
        end_at=None, timezone_name="Europe/Bucharest", format="in_person", venue_text=None,
        city_text="Bucharest", country_code="RO", lat=44.4268, lng=26.1025,
        registration_deadline=datetime(2027, 1, 20, 23, 59), prize_text=None,
        tags_json="[]", fetched_at=datetime(2026, 12, 14), also_sources_json="[]",
    ))
    session.commit()
    body = client.get("/api/events", params={"scope": "region", "country": "RO"}).json()
    assert body["scope"] == "region" and body["radius_km"] == 100.0
    assert body["events"][0]["title"] == "Hack One"
    assert body["events"][0]["registration_status"] in ("open", "closing_soon")


def test_default_home_is_bucharest_on_first_read(tmp_path):
    client = _client(tmp_path)
    home = client.get("/api/home").json()
    assert home["country_code"] == "RO"
    assert "Bucharest" in home["display_name"]


def test_utc_times_are_sent_with_an_offset():  # browsers read a time with no offset as local time
    from datetime import datetime

    from hackfind.api import _iso_utc

    assert _iso_utc(datetime(2026, 12, 15, 11, 18)) == "2026-12-15T11:18:00+00:00"
