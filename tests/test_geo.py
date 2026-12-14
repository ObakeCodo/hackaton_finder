import httpx
import respx

from hackfind.db import get_session
from hackfind.geo import Geocoder, GeoResult, haversine_km
from hackfind.models import GeocodeCache

NOMINATIM = "https://nominatim.openstreetmap.org/search"


def test_haversine_identical_points_is_zero():
    assert haversine_km(44.4268, 26.1025, 44.4268, 26.1025) == 0


def test_haversine_bucharest_to_ploiesti_is_between_55_and_65_km():
    d = haversine_km(44.4268, 26.1025, 44.9461, 26.0215)
    assert 55 <= d <= 65


def _bucharest_payload():
    return [
        {
            "display_name": "Bucharest, Romania",
            "lat": "44.4267674",
            "lon": "26.1025384",
            "address": {"country_code": "ro"},
        }
    ]


@respx.mock
def test_geocode_returns_result_with_upper_case_country(tmp_path):
    respx.get(NOMINATIM).mock(return_value=httpx.Response(200, json=_bucharest_payload()))
    session = get_session(tmp_path / "g.db")
    geo = Geocoder(session, httpx.Client(), clock=lambda: 0.0, sleep=lambda s: None)
    result = geo.geocode("Bucharest", "RO")
    assert isinstance(result, GeoResult)
    assert result.country_code == "RO"
    assert abs(result.lat - 44.4267674) < 1e-6


@respx.mock
def test_second_identical_call_is_served_from_cache(tmp_path):
    route = respx.get(NOMINATIM).mock(return_value=httpx.Response(200, json=_bucharest_payload()))
    session = get_session(tmp_path / "g.db")
    geo = Geocoder(session, httpx.Client(), clock=lambda: 0.0, sleep=lambda s: None)
    geo.geocode("Bucharest", "RO")
    geo.geocode("  bucharest ", "RO")  # normalised to the same key
    assert route.call_count == 1
    assert session.get(GeocodeCache, "bucharest|ro") is not None


@respx.mock
def test_calls_are_spaced_by_min_interval(tmp_path):
    respx.get(NOMINATIM).mock(return_value=httpx.Response(200, json=_bucharest_payload()))
    session = get_session(tmp_path / "g.db")
    clock_values = iter([0.0, 0.2, 0.2, 1.5])  # clock reads: first call, second call's check
    slept: list[float] = []
    geo = Geocoder(
        session,
        httpx.Client(),
        clock=lambda: next(clock_values),
        sleep=slept.append,
        min_interval_s=1.0,
    )
    geo.geocode("Bucharest", "RO")
    geo.geocode("Cluj-Napoca", "RO")
    assert slept and abs(slept[0] - 0.8) < 1e-9  # waits the remaining 0.8 s


@respx.mock
def test_no_results_returns_none_not_error(tmp_path):
    respx.get(NOMINATIM).mock(return_value=httpx.Response(200, json=[]))
    session = get_session(tmp_path / "g.db")
    geo = Geocoder(session, httpx.Client(), clock=lambda: 0.0, sleep=lambda s: None)
    assert geo.geocode("Bucharestt", "RO") is None
