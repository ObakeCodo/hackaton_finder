# Hackathon Finder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local app, installed once and started from a terminal command, that opens a browser dashboard on localhost listing hackathons open for registration, with City / Region / Country scope, a country switcher, an online toggle, and a registration status badge on every card.

**Architecture:** A Python package. FastAPI serves a JSON API and a prebuilt React + Vite dashboard. Source adapters (Devpost, then Luma, then MLH) normalise listings into one shared shape and store them in SQLite. The app refreshes listings on every launch, in the background. Queries filter by haversine distance from a stored home point and by country code, and derive a registration status.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2 + SQLite, httpx, selectolax (HTML parsing), pytest + respx (HTTP mocking), React + Vite + TypeScript (bundled into the package; no Node at runtime), Vitest + Testing Library for the UI.

**Spec:** `docs/superpowers/specs/2026-12-14-hackathon-finder-design.md`. Read it with this plan. Calls marked [my call] there are not yet confirmed by the user.

## Global Constraints

- Python 3.12 or newer. No Node.js required to run the installed app.
- Bind only to `127.0.0.1`.
- Default port `8765`; if occupied, pick the next free port and print it.
- Radii: `CITY_RADIUS_KM = 15`, `REGION_RADIUS_KM = 100`.
- Registration status: `CLOSING_SOON_DAYS = 7`. States: `open`, `closing_soon`, `closed`, `unknown`.
- Default home location on first run: Bucharest, RO.
- Nominatim geocoding: at most 1 request per second, identifying `User-Agent`, results cached.
- Scraping: honour `robots.txt`; at least 2 seconds between requests to the same host; cache raw responses as test fixtures.
- Times stored in UTC with the source IANA timezone; displayed in event local time with the timezone abbreviation.
- Online events: included in all scopes when the online toggle is on; excluded entirely when it is off.

## Review Focus

1. Home city cannot be geocoded (typo, no network): the app starts, shows an inline error, and lets the user pick a city.
2. One source is down or its markup changed: other sources still render, and the UI shows which source failed and when.
3. In-person event without coordinates: kept in country scope; included in city or region only when its city text matches the home city.
4. Same hackathon listed by two sources (same normalised URL): shown once, with both sources linked.
5. Port 8765 already in use: the app picks another port and prints it.
6. Country with zero events: an empty state with a refresh button, not a blank grid.
7. Event starting near midnight across timezones: shown in the event's local time, with the timezone.
8. Registration deadline missing from the source: status is `unknown`, never guessed.

Each line has a test in the task that owns the code, marked "[RF n]".

---

## File Structure

- `pyproject.toml`: package metadata; entry point `hackfind = hackfind.cli:main`
- `src/hackfind/config.py`: constants and paths
- `src/hackfind/db.py`, `src/hackfind/models.py`: SQLite engine and ORM models
- `src/hackfind/geo.py`, `src/hackfind/countries.py`: haversine, geocoder, country data
- `src/hackfind/status.py`: registration status derivation (pure function)
- `src/hackfind/sources/base.py`: `RawEvent`, `SourceAdapter`
- `src/hackfind/sources/devpost.py`, `luma.py`, `mlh.py`: adapters, in that order
- `src/hackfind/ingest.py`: runs adapters, dedupes, upserts, records source runs
- `src/hackfind/query.py`: scope, online toggle, sort, status
- `src/hackfind/api.py`: FastAPI routes and static mount
- `src/hackfind/cli.py`: `hackfind`, `hackfind refresh`, `hackfind set-location`
- `frontend/src/`: `App.tsx`, `api.ts`, `components/ScopeSwitch.tsx`, `CountrySelect.tsx`, `OnlineToggle.tsx`, `EventCard.tsx`, `StatusBadge.tsx`, `EmptyState.tsx`, `SourceNotice.tsx`
- `tests/`: mirrors `src/hackfind/`; fixtures in `tests/fixtures/<source>/`

## Shared Interfaces

```python
# config.py
CITY_RADIUS_KM: float = 15.0
REGION_RADIUS_KM: float = 100.0
CLOSING_SOON_DAYS: int = 7
DEFAULT_PORT: int = 8765
USER_AGENT: str
def data_dir() -> Path: ...

# geo.py
def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float: ...

@dataclass(frozen=True)
class GeoResult:
    display_name: str
    country_code: str   # ISO alpha-2, upper case
    lat: float
    lng: float

class Geocoder:
    def __init__(self, session: Session, http: httpx.Client, clock: Callable[[], float] = time.monotonic, min_interval_s: float = 1.0) -> None: ...
    def geocode(self, query: str, country_code: str | None) -> GeoResult | None: ...

# status.py
RegistrationStatus = Literal["open", "closing_soon", "closed", "unknown"]
def registration_status(deadline: datetime | None, now: datetime) -> RegistrationStatus: ...

# sources/base.py
@dataclass(frozen=True)
class RawEvent:
    source: str                 # "devpost" | "luma" | "mlh"
    source_id: str
    title: str
    url: str                    # official event or registration page
    start_at: datetime          # timezone-aware
    end_at: datetime | None
    timezone_name: str          # IANA
    format: Literal["online", "in_person", "hybrid"]
    venue_text: str | None
    city_text: str | None
    country_code: str | None    # ISO alpha-2 when the source gives it
    registration_deadline: datetime | None
    prize_text: str | None
    tags: list[str]

class SourceAdapter(Protocol):
    name: str
    def fetch(self, client: httpx.Client) -> list[RawEvent]: ...

# query.py
@dataclass(frozen=True)
class EventView:
    id: int
    title: str
    url: str
    sources: list[str]
    start_local: datetime
    timezone_name: str
    days_until_start: int
    format: str
    venue_text: str | None
    city_text: str | None
    country_code: str | None
    distance_km: float | None
    registration_status: RegistrationStatus
    days_to_register: int | None
    prize_text: str | None

def list_events(session, scope: Literal["city", "region", "country"], home: HomeLocation,
                country_code: str | None, include_online: bool,
                today: date, now: datetime,
                include_closed: bool = False) -> list[EventView]: ...
```

---

## Milestone 1: Core and Devpost

### Task 1: Package scaffold and config

**Files:**
- Create: `pyproject.toml`, `src/hackfind/__init__.py`, `src/hackfind/config.py`
- Test: `tests/test_config.py`

**Interfaces:** Produces the constants and `data_dir()` above.

- [ ] **Step 1: Write failing tests**: constants have the values in Global Constraints; `data_dir()` returns a path ending in `hackfind` and creates it under a `tmp_path` override.
- [ ] **Step 2: Run** `pytest tests/test_config.py -v`; expect FAIL (module missing).
- [ ] **Step 3: Implement** `config.py` and `pyproject.toml` with `[project.scripts] hackfind = "hackfind.cli:main"`.
- [ ] **Step 4: Run** the same test; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "scaffold package and config"`

### Task 2: Database models

**Files:**
- Create: `src/hackfind/db.py`, `src/hackfind/models.py`
- Test: `tests/test_models.py`

**Interfaces:** Produces `Event`, `GeocodeCache`, `SourceRun`, `HomeLocation`, `get_session(path=None) -> Session`.

`Event` columns: `id`, `source`, `source_id`, `title`, `url`, `start_at`, `end_at`, `timezone_name`, `format`, `venue_text`, `city_text`, `country_code`, `lat`, `lng`, `registration_deadline`, `prize_text`, `tags_json`, `fetched_at`; `UNIQUE(source, source_id)`; index on `(country_code, start_at)`.

`SourceRun` columns: `id`, `source`, `ran_at`, `ok`, `count`, `error`.

- [ ] **Step 1: Write failing tests**: duplicate `(source, source_id)` raises `IntegrityError`; `GeocodeCache` lookup by normalised query returns the stored row.
- [ ] **Step 2: Run** `pytest tests/test_models.py -v`; expect FAIL.
- [ ] **Step 3: Implement** the models and indexes.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add sqlite models"`

### Task 3: Geo utilities and geocoder

**Files:**
- Create: `src/hackfind/geo.py`, `src/hackfind/countries.py`
- Test: `tests/test_geo.py`

**Interfaces:** Consumes `GeocodeCache`. Produces `haversine_km`, `GeoResult`, `Geocoder`.

- [ ] **Step 1: Write failing tests**:
  - `haversine_km` between identical points is 0.
  - Bucharest (44.4268, 26.1025) to Ploiești (44.9461, 26.0215) is between 55 and 65 km.
  - `geocode("Bucharest", "RO")` with a mocked Nominatim response returns `GeoResult` with `country_code == "RO"`.
  - A second identical call makes no HTTP request.
  - Two calls within `min_interval_s` are spaced by the injected clock.
  - No results returns `None`, not an exception. [RF 1]
- [ ] **Step 2: Run** `pytest tests/test_geo.py -v`; expect FAIL.
- [ ] **Step 3: Implement** haversine (Earth radius 6371.0088 km), the throttle with the injected clock, the cache, and the ISO alpha-2 country list.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add geo utilities and cached geocoder"`

### Task 4: Registration status

**Files:**
- Create: `src/hackfind/status.py`
- Test: `tests/test_status.py`

**Interfaces:** Produces `registration_status(deadline, now)`.

- [ ] **Step 1: Write failing tests**: `None` deadline returns `"unknown"` [RF 8]; deadline 10 days ahead returns `"open"`; 7 days ahead returns `"closing_soon"`; deadline in the past returns `"closed"`; the boundary uses `CLOSING_SOON_DAYS`.
- [ ] **Step 2: Run** the tests; expect FAIL.
- [ ] **Step 3: Implement** as a pure function.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add registration status derivation"`

### Task 5: Source adapter contract and Devpost adapter

**Files:**
- Create: `src/hackfind/sources/base.py`, `src/hackfind/sources/devpost.py`
- Test: `tests/sources/test_devpost.py`; fixture `tests/fixtures/devpost/hackathons_page1.json`

**Interfaces:** Produces `RawEvent`, `SourceAdapter`, `DevpostAdapter` (`name == "devpost"`).

Notes: the listing comes from the JSON endpoint at `https://devpost.com/api/hackathons`, which accepts a `status` filter (`open`, `upcoming`, `ended`) and is paged at 40 per page. It is undocumented, so every field is read defensively. Fetch with `status=open` and `status=upcoming`.

- [ ] **Step 1: Write failing tests** against the fixture:
  - Returns the expected number of `RawEvent`s.
  - A `location` of "Online" maps to `format == "online"` with `country_code is None`.
  - A missing deadline field does not raise; `registration_deadline` is `None` [RF 8].
  - Paging: requests `page=2` only while the response says more pages exist (respx).
  - Items with no id or URL are skipped, not raised.
- [ ] **Step 2: Run** `pytest tests/sources/test_devpost.py -v`; expect FAIL.
- [ ] **Step 3: Implement** `fetch` with paging and a 2-second delay, and `_to_raw_event(item) -> RawEvent | None`.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add devpost adapter"`

### Task 6: Ingestion, dedupe, and source run log

**Files:**
- Create: `src/hackfind/ingest.py`
- Test: `tests/test_ingest.py`

**Interfaces:** Consumes adapters, `Geocoder`, models. Produces `run_refresh(session, adapters, geocoder, http) -> RefreshReport`, where `RefreshReport` lists per-source `ok`, `count`, `error`, and `ran_at`.

- [ ] **Step 1: Write failing tests**:
  - One adapter raises: the other adapter's events are stored, and the failing one has `SourceRun(ok=False)` [RF 2].
  - Same normalised URL from two sources: stored once, with both sources recorded [RF 4].
  - In-person event with `venue_text` and no coordinates: geocoded; if geocoding returns `None`, stored with `lat=None` [RF 3].
- [ ] **Step 2: Run** `pytest tests/test_ingest.py -v`; expect FAIL.
- [ ] **Step 3: Implement** the refresh loop, URL normalisation (lowercase host, strip trailing slash and query string), and upsert.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add ingestion with dedupe and source status"`

### Task 7: Query layer

**Files:**
- Create: `src/hackfind/query.py`
- Test: `tests/test_query.py`

**Interfaces:** Consumes `Event`, `HomeLocation`, `haversine_km`, `registration_status`, config. Produces `list_events` and `EventView` (see Shared Interfaces).

- [ ] **Step 1: Write failing tests** with a seeded database:
  - `scope="city"` includes an event 8 km from home and excludes one 40 km away.
  - `scope="region"` includes the 40 km event and excludes one 120 km away.
  - `scope="country"` with `"RO"` returns only RO events, including ones with no coordinates [RF 3].
  - `include_online=False` removes online events from all scopes; `True` includes them in all scopes.
  - Events that have already started are excluded.
  - Default order: `open` and `closing_soon` before `unknown`, then by `start_at` ascending. `closed` events are excluded unless `include_closed=True`.
  - An event at 23:30 `America/New_York` returns `start_local` in that zone with `timezone_name` set [RF 7].
  - `days_to_register` is `None` when the deadline is `None` [RF 8].
- [ ] **Step 2: Run** `pytest tests/test_query.py -v`; expect FAIL.
- [ ] **Step 3: Implement** in Python with haversine over candidates. The dataset is small, so no spatial index.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add scope, online and status queries"`

### Task 8: HTTP API

**Files:**
- Create: `src/hackfind/api.py`
- Test: `tests/test_api.py`

**Interfaces:** Consumes `list_events`, `run_refresh`, `HomeLocation`. Produces:
- `GET /api/events?scope=city|region|country&country=RO&online=true|false&include_closed=false` returns `{events, scope, radius_km, failed_sources, last_refreshed}`
- `GET /api/countries` returns countries with stored events and counts
- `GET /api/home` and `PUT /api/home` (body `{query, country}`; geocoded server-side)
- `POST /api/refresh` returns `RefreshReport`
- `GET /` and static assets from `hackfind/static/` (the built frontend)

- [ ] **Step 1: Write failing tests** with `TestClient`:
  - Invalid scope returns 422.
  - `PUT /api/home` with an unknown city returns 422 and a message [RF 1].
  - `failed_sources` reflects the latest `SourceRun` rows [RF 2].
  - `country` with no events returns an empty list, not an error [RF 6].
- [ ] **Step 2: Run** `pytest tests/test_api.py -v`; expect FAIL.
- [ ] **Step 3: Implement** the routes and the static mount.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add http api"`

### Task 9: Frontend dashboard

**Files:**
- Create: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/App.tsx`, `frontend/src/api.ts`, and components listed under File Structure
- Test: `frontend/src/components/ScopeSwitch.test.tsx`, `EventCard.test.tsx`, `StatusBadge.test.tsx`

**Interfaces:** Consumes the Task 8 routes.

Layout (from the design spec): top bar with the scope switch (City · Region · Country), country dropdown, online toggle, last-refreshed line with refresh button; a card grid. Each card: title, local date and time with timezone, format badge, city only (no street address; `venue_text` is stored but not rendered), status badge with days to register and days until the event, prize, source names, and an external button to the official registration page (`rel="noopener"`). Empty state names the scope and offers to widen it. Failed sources appear as a notice with the source name and time.

Card click opens a light detail popup (`EventDetail`) showing only the fields the card already has: title, local dates with timezone, format, city, status, source names, and the registration link. Close with a button or Escape. No descriptions, prizes or organizers in v1.

- [ ] **Step 1: Write failing component tests**:
  - `ScopeSwitch` calls `onChange("region")` when the Region option is clicked.
  - `EventDetail` shows the title, city and a registration link with `rel="noopener"`, and calls `onClose` on Escape.
  - `StatusBadge` renders "Closing soon · 3 days" for `closing_soon` with 3 days left, and "Unknown" for `unknown` [RF 8].
  - `EventCard` renders the title and a link with `rel="noopener"` and the source URL.
  - `OnlineToggle` calls `onChange(false)` when turned off.
- [ ] **Step 2: Run** `npm test -- --run`; expect FAIL.
- [ ] **Step 3: Implement** components and `App.tsx` state (scope, country, online, data, failed sources).
- [ ] **Step 4: Run** `npm test -- --run` and `npm run build`; expect PASS and `dist/` produced.
- [ ] **Step 5: Commit** `git commit -m "add dashboard ui"`

### Task 10: CLI and browser launch

**Files:**
- Create: `src/hackfind/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:** Consumes `api.app`, `ingest.run_refresh`, `config`. Produces `main()` with `run` (default), `refresh`, `set-location`.

Behaviour: `run` starts refresh in the background, starts Uvicorn bound to `127.0.0.1`, and opens the browser after the server is listening.

- [ ] **Step 1: Write failing tests**:
  - `refresh` with stubbed adapters exits 0.
  - Port 8765 occupied: `run` picks another port and prints it [RF 5].
  - `webbrowser.open` is called with the URL (monkeypatched).
  - `run` triggers a refresh at startup (stubbed).
- [ ] **Step 2: Run** `pytest tests/test_cli.py -v`; expect FAIL.
- [ ] **Step 3: Implement** with `argparse`.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add cli with refresh on launch"`

### Task 11: Packaging and install check

**Files:**
- Modify: `pyproject.toml` (package data for `hackfind/static`), `README.md` (install and run section)

- [ ] **Step 1:** `npm run build` in `frontend/` copies `dist/` into `src/hackfind/static/`. Then `python -m build`; expect a wheel containing `hackfind/static/index.html`.
- [ ] **Step 2:** In a clean environment, `pipx install dist/*.whl`, then `hackfind`; expect the browser to open to a populated dashboard.
- [ ] **Step 3: Commit** `git commit -m "package app with bundled frontend"`

**Milestone 1 gate:** Devpost is live end to end. Before moving on, run the verification gate below for Devpost-only data.

---

## Milestone 2: Luma

### Task 12: Luma adapter

**Files:**
- Create: `src/hackfind/sources/luma.py`
- Test: `tests/sources/test_luma.py`; fixtures `tests/fixtures/luma/bucharest.html` (or JSON captured from the city page)

**Interfaces:** Produces `LumaAdapter` (`name == "luma"`). Consumes `RawEvent`.

Notes: Luma's search and discover pages show public in-person events with a recognised location. Private and online events do not appear there, so the adapter reads only in-person events. Cities are configured as place slugs (for example `bucharest`), not crawled. Romanian places are the priority; other countries are added as slugs in config.

- [ ] **Step 1: Write failing tests** against the saved fixture:
  - Parses events into `RawEvent`s with `format == "in_person"`.
  - Events whose registration page is gated (no address visible) keep `venue_text=None` and still get `city_text` from the place slug [RF 3].
  - Missing deadline gives `registration_deadline=None` [RF 8].
  - A place with no page returns an empty list and a `SourceRun` warning, not an exception [RF 2].
- [ ] **Step 2: Run** `pytest tests/sources/test_luma.py -v`; expect FAIL.
- [ ] **Step 3: Implement** with `selectolax`; selectors and slugs in module-level constants.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add luma adapter"`

### Task 13: Register Luma in the refresh

**Files:**
- Modify: `src/hackfind/cli.py`, `src/hackfind/api.py` (adapter list)
- Test: `tests/test_ingest.py` (add a case)

- [ ] **Step 1: Write a failing test** that a refresh with Devpost and Luma stubs stores both sources and the UI-facing `failed_sources` reports Luma failing alone when it does.
- [ ] **Step 2: Run** it; expect FAIL.
- [ ] **Step 3: Implement** the adapter registration in one shared list.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "register luma adapter"`

**Milestone 2 gate:** Romanian events visible in City and Region for Bucharest.

---

## Milestone 3: MLH

### Task 14: MLH adapter

**Files:**
- Create: `src/hackfind/sources/mlh.py`
- Test: `tests/sources/test_mlh.py`; fixture `tests/fixtures/mlh/season.html`

**Interfaces:** Produces `MLHAdapter` (`name == "mlh"`).

Notes: no official public JSON API was found. The adapter scrapes the season listing; every CSS selector lives in one module so breakage is a one-file fix. The registration deadline is usually not on the listing, so `registration_deadline` is `None` and status shows as `unknown`.

- [ ] **Step 1: Write failing tests** against the fixture: cards become `RawEvent`s with country codes mapped through `countries.py`; a card with no date is skipped with a warning; `registration_deadline is None` [RF 8].
- [ ] **Step 2: Run** `pytest tests/sources/test_mlh.py -v`; expect FAIL.
- [ ] **Step 3: Implement** the parser.
- [ ] **Step 4: Run** the tests; expect PASS.
- [ ] **Step 5: Commit** `git commit -m "add mlh adapter"`

### Task 15: Register MLH in the refresh

Same shape as Task 13. Commit `git commit -m "register mlh adapter"`.

---

## Verification Gate (run at the end of each milestone)

- [ ] `pytest -q` passes with zero failures.
- [ ] `npm test -- --run` passes.
- [ ] `hackfind refresh` against live sources: each source reports `ok` or a clear error. No source is silently empty.
- [ ] Browser check: City ≤ Region ≤ Country counts for the same home; the online toggle changes counts; the country dropdown changes results; no console errors; a forced source failure shows a notice, not a blank page.
- [ ] Bucharest check: at least one Romanian event appears in City or Region once Luma is live.

---

## Future Features (not in this plan)

1. Watchlist: add creator or organizer sites; the app checks them on each refresh.
2. Paste box: paste an event link; the app adds and tracks it.
3. Possible later source: the EU Digital Skills Jobs Platform, which lists Bucharest events.
4. Street address on cards. Parked by the user: cards show city only for now. `venue_text` is already stored, so this is a display change later.
5. Saved events: a Saved view for events not yet decided on.
6. Registered vs. not registered: a per-event status set by the user (not registered, registered, attended); the default view hides registered events.
7. History: a view of past registered events, with a count.
8. Rich detail popup: descriptions, prizes and organizers. Needs each adapter to capture those fields.
