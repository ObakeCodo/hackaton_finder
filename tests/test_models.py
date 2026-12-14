from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from hackfind.db import get_session
from hackfind.models import Event, GeocodeCache, HomeLocation, SourceRun


def _event(source_id: str = "abc", source: str = "devpost") -> Event:
    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    return Event(
        source=source,
        source_id=source_id,
        title="Test Hack",
        url=f"https://example.com/{source_id}",
        start_at=now,
        end_at=None,
        timezone_name="Europe/Bucharest",
        format="in_person",
        venue_text=None,
        city_text="Bucharest",
        country_code="RO",
        lat=44.4268,
        lng=26.1025,
        registration_deadline=None,
        prize_text=None,
        tags_json="[]",
        fetched_at=now,
    )


def test_duplicate_source_and_source_id_is_rejected(tmp_path):
    session = get_session(tmp_path / "t.db")
    session.add(_event("abc"))
    session.commit()
    session.add(_event("abc"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_same_source_id_from_different_sources_is_allowed(tmp_path):
    session = get_session(tmp_path / "t.db")
    session.add(_event("abc", source="devpost"))
    session.add(_event("abc", source="luma"))
    session.commit()
    assert session.query(Event).count() == 2


def test_geocode_cache_lookup_returns_stored_row(tmp_path):
    session = get_session(tmp_path / "t.db")
    session.add(
        GeocodeCache(
            query="bucharest|ro",
            display_name="Bucharest, Romania",
            country_code="RO",
            lat=44.4268,
            lng=26.1025,
        )
    )
    session.commit()
    row = session.get(GeocodeCache, "bucharest|ro")
    assert row is not None
    assert row.country_code == "RO"


def test_source_run_and_home_location_persist(tmp_path):
    session = get_session(tmp_path / "t.db")
    session.add(SourceRun(source="devpost", ran_at=datetime(2026, 12, 14, tzinfo=timezone.utc), ok=True, count=3, error=None))
    session.add(HomeLocation(id=1, display_name="Bucharest, Romania", country_code="RO", lat=44.4268, lng=26.1025))
    session.commit()
    assert session.query(SourceRun).one().count == 3
    assert session.get(HomeLocation, 1).country_code == "RO"
