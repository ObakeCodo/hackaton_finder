from datetime import datetime, timedelta, timezone

from hackfind.status import registration_status

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


def test_missing_deadline_is_unknown():  # [RF 8]
    assert registration_status(None, NOW) == "unknown"


def test_deadline_ten_days_ahead_is_open():
    assert registration_status(NOW + timedelta(days=10), NOW) == "open"


def test_deadline_exactly_seven_days_ahead_is_closing_soon():
    assert registration_status(NOW + timedelta(days=7), NOW) == "closing_soon"


def test_deadline_one_day_ahead_is_closing_soon():
    assert registration_status(NOW + timedelta(days=1), NOW) == "closing_soon"


def test_deadline_in_the_past_is_closed():
    assert registration_status(NOW - timedelta(hours=1), NOW) == "closed"


def test_deadline_exactly_now_is_closed():
    assert registration_status(NOW, NOW) == "closed"
