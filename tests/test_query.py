from datetime import date, datetime

from hackfind.db import get_session
from hackfind.models import Event, HomeLocation
from hackfind.query import list_events

TODAY = date(2026, 12, 14)
NOW = datetime(2026, 12, 14, 12, 0)  # naive UTC, as stored
HOME_LAT, HOME_LNG = 44.4268, 26.1025


def _ev(session, sid, *, lat=None, lng=None, cc="RO", city="Bucharest", fmt="in_person",
        start=datetime(2027, 2, 10, 9, 0), deadline=datetime(2027, 1, 20), tz="Europe/Bucharest",
        source="devpost"):
    session.add(Event(
        source=source, source_id=sid, title=f"Hack {sid}", url=f"https://{sid}.example.com/",
        url_key=f"https://{sid}.example.com", start_at=start, end_at=None, timezone_name=tz,
        format=fmt, venue_text=None, city_text=city, country_code=cc, lat=lat, lng=lng,
        registration_deadline=deadline, prize_text=None, tags_json="[]", fetched_at=NOW,
        also_sources_json="[]",
    ))


def _seeded(tmp_path):
    s = get_session(tmp_path / "q.db")
    _ev(s, "a", lat=HOME_LAT, lng=HOME_LNG)                          # 0 km
    _ev(s, "b", lat=44.4968, lng=HOME_LNG)                           # ~8 km
    _ev(s, "c", lat=44.8000, lng=HOME_LNG)                           # ~41 km
    _ev(s, "d", lat=45.6000, lng=HOME_LNG)                           # ~130 km
    _ev(s, "e", lat=None, lng=None, city="Iași")                     # RO, no coords
    _ev(s, "f", cc=None, city=None, fmt="online", lat=None, lng=None)
    _ev(s, "g", lat=None, lng=None, city="Bucharest", cc="RO",
        deadline=None)                                               # unknown status, no coords
    _ev(s, "past", lat=HOME_LAT, lng=HOME_LNG, start=datetime(2026, 12, 1, 9, 0))
    _ev(s, "closed", lat=HOME_LAT, lng=HOME_LNG, deadline=datetime(2026, 12, 10))
    _ev(s, "ny", lat=None, lng=None, cc="US", city="New York", tz="America/New_York",
        start=datetime(2027, 2, 11, 4, 30))
    s.add(HomeLocation(id=1, display_name="Bucharest, Romania", country_code="RO", lat=HOME_LAT, lng=HOME_LNG))
    s.commit()
    return s


def _home(s):
    return s.get(HomeLocation, 1)


def _ids(views):
    return {v.title.split()[-1] for v in views}


def test_city_scope_is_within_15_km(tmp_path):
    s = _seeded(tmp_path)
    ids = _ids(list_events(s, "city", _home(s), None, False, TODAY, NOW))
    assert "a" in ids and "b" in ids
    assert "c" not in ids and "d" not in ids


def test_region_scope_is_within_100_km(tmp_path):
    s = _seeded(tmp_path)
    ids = _ids(list_events(s, "region", _home(s), None, False, TODAY, NOW))
    assert "c" in ids
    assert "d" not in ids


def test_country_scope_returns_only_that_country(tmp_path):  # [RF 3]
    s = _seeded(tmp_path)
    ids = _ids(list_events(s, "country", _home(s), "RO", False, TODAY, NOW))
    assert {"a", "b", "c", "d", "e"} <= ids
    assert "ny" not in ids


def test_online_toggle_off_removes_online_from_every_scope(tmp_path):
    s = _seeded(tmp_path)
    for scope in ("city", "region", "country"):
        ids = _ids(list_events(s, scope, _home(s), "RO", False, TODAY, NOW))
        assert "f" not in ids, scope


def test_online_toggle_on_includes_online_in_every_scope(tmp_path):
    s = _seeded(tmp_path)
    for scope in ("city", "region", "country"):
        ids = _ids(list_events(s, scope, _home(s), "RO", True, TODAY, NOW))
        assert "f" in ids, scope


def test_started_events_are_excluded(tmp_path):
    s = _seeded(tmp_path)
    ids = _ids(list_events(s, "region", _home(s), "RO", True, TODAY, NOW))
    assert "past" not in ids


def test_closed_events_hidden_unless_requested(tmp_path):
    s = _seeded(tmp_path)
    hidden = _ids(list_events(s, "region", _home(s), "RO", True, TODAY, NOW))
    shown = _ids(list_events(s, "region", _home(s), "RO", True, TODAY, NOW, include_closed=True))
    assert "closed" not in hidden and "closed" in shown


def test_open_before_unknown_then_by_start(tmp_path):
    s = _seeded(tmp_path)
    views = list_events(s, "country", _home(s), "RO", False, TODAY, NOW)
    statuses = [v.registration_status for v in views]
    first_unknown = statuses.index("unknown")
    assert all(st in ("open", "closing_soon") for st in statuses[:first_unknown])
    assert statuses[first_unknown:] == ["unknown"] * len(statuses[first_unknown:])


def test_timezone_is_converted_to_event_local_time(tmp_path):  # [RF 7]
    s = _seeded(tmp_path)
    views = list_events(s, "country", _home(s), "US", False, TODAY, NOW)
    ny = [v for v in views if v.title.endswith("ny")][0]
    assert ny.timezone_name == "America/New_York"
    assert (ny.start_local.hour, ny.start_local.minute) == (23, 30)


def test_days_to_register_is_none_without_deadline(tmp_path):  # [RF 8]
    s = _seeded(tmp_path)
    views = list_events(s, "country", _home(s), "RO", False, TODAY, NOW)
    unknown = [v for v in views if v.registration_status == "unknown"][0]
    assert unknown.days_to_register is None
