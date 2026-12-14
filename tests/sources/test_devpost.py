import json
from pathlib import Path

import httpx
import respx

from hackfind.sources.devpost import DevpostAdapter, LISTING_URL

FIXTURE = Path(__file__).parent.parent / "fixtures" / "devpost" / "hackathons_page1.json"


def _page1():
    return json.loads(FIXTURE.read_text())


@respx.mock
def test_parses_valid_items_and_skips_ones_without_id_or_url():
    respx.get(LISTING_URL).mock(return_value=httpx.Response(200, json=_page1()))
    events = DevpostAdapter(page_delay_s=0).fetch(httpx.Client())
    titles = [e.title for e in events]
    assert "Missing id" not in titles
    assert "Missing url" not in titles
    assert "Undated Listing" not in titles  # no dates: cannot be placed, skipped
    assert len(events) == 6  # 3 dated valid items, each fetched for status open and upcoming


@respx.mock
def test_online_location_maps_to_online_format_without_country():
    respx.get(LISTING_URL).mock(return_value=httpx.Response(200, json=_page1()))
    events = DevpostAdapter(page_delay_s=0).fetch(httpx.Client())
    online = [e for e in events if e.title == "Lumen Online Sprint"][0]
    assert online.format == "online"
    assert online.country_code is None


@respx.mock
def test_item_without_dates_is_skipped_not_raised():  # [RF 8] no date means no deadline and no start
    respx.get(LISTING_URL).mock(return_value=httpx.Response(200, json=_page1()))
    events = DevpostAdapter(page_delay_s=0).fetch(httpx.Client())
    assert all(e.title != "Undated Listing" for e in events)


@respx.mock
def test_submission_period_end_becomes_registration_deadline():
    respx.get(LISTING_URL).mock(return_value=httpx.Response(200, json=_page1()))
    events = DevpostAdapter(page_delay_s=0).fetch(httpx.Client())
    ai = [e for e in events if e.title == "Northwind AI Build Weekend"][0]
    assert ai.start_at.year == 2027 and ai.start_at.month == 2 and ai.start_at.day == 10
    assert ai.registration_deadline is not None
    assert ai.registration_deadline.day == 14


@respx.mock
def test_pages_are_requested_while_meta_reports_more(tmp_path):
    page2 = {"meta": {"total_pages": 2}, "hackathons": []}
    page1 = {"meta": {"total_pages": 2}, "hackathons": []}
    route = respx.get(LISTING_URL).mock(
        side_effect=[httpx.Response(200, json=page1), httpx.Response(200, json=page2),
                     httpx.Response(200, json=page1), httpx.Response(200, json=page2)]
    )
    DevpostAdapter(page_delay_s=0).fetch(httpx.Client())
    requested_pages = [c.request.url.params.get("page") for c in route.calls]
    assert "2" in requested_pages
    assert requested_pages.count("2") == 2  # once per status: open and upcoming
