# Hackathon Finder: Design

Status: drafted from the brainstorming Q&A on 2026-12-14. Calls marked **[my call]** were not decided by the user and should be confirmed.

## Intent

Whenever the user decides to register for a hackathon, they want the open ones in front of them immediately, with as little friction as possible. Today they search site by site every time. They have registered on one platform so far, and they usually learn about events from a content creator's post and then hunt down the official page.

The app is a local tool, started from a terminal, that shows what can be registered for now.

## Goals

- Open the app and see hackathons open for registration, without searching anywhere else.
- Each card shows the registration state, days until the event, and a link straight to the official registration page.
- Switch between City (about 15 km), Region (100 km), and Country scope.
- Switch country.
- Toggle online-only events on and off in every scope.
- Listings are refreshed each time the app launches.

## Non-goals (v1)

- Tracking creators or organizers you hear about (watchlist, paste a link). Parked as future features.
- Accounts, sync between machines, notifications, or calendar integration.
- Registering on the user's behalf.
- Historical archive. Past events are not shown.

## Anti-goals

- A dashboard that looks complete but hides sources that failed. A failed source must be visible.
- Search results that require the user to re-run a search to see anything.

## Constraints

- Runs locally on the user's computer, started from a terminal. Binds to localhost only.
- No Node.js needed at runtime. The React UI is built once and bundled into the Python package.
- Sources are public listing pages and public data endpoints only. No paid APIs in v1.
- Data sources in order: Devpost (v1), Luma (second), MLH (third).

## Approach (chosen)

Python package with a FastAPI backend that serves a prebuilt React + Vite dashboard and a JSON API. SQLite stores events. Each source is an adapter that normalises its listings into one shared shape. Installed with `pipx install`, started with `hackfind`, which opens the browser.

Alternatives considered:
- **Python + server-rendered HTMX:** no React build step, fewer parts, but filters need page reloads. Rejected for the interactive scope and toggle.
- **Tauri desktop app:** a real window, but heavier to package, and it changes the "opens in browser" flow the user described. Rejected for v1.

The user's existing React projects make the React choice familiar.

## Sources and coverage

| Order | Source | Why | Method |
|---|---|---|---|
| 1 | Devpost | Largest English listing; the user's only current platform | Public JSON listing endpoint (undocumented), paged |
| 2 | Luma | Most Romanian hackathons found were posted here | City place pages (Bucharest and others); public in-person events only |
| 3 | MLH | Student events, many in Europe; few Romanian events found | Scrape the season listing |

Considered and not used in v1:
- Eventbrite: no public search API since 2019/2020.
- Meetup: its API now requires a Pro subscription. Community scrapers exist.
- EU Digital Skills Jobs Platform: lists Bucharest events and is a stable official source. Candidate for a later source.
- hackathon.com country pages: results found were from 2019, so not relied on.

**Known gap:** Romanian coverage depends mostly on Luma and on organizers' own pages. Expect a thinner list in Romania than in the big international listings.

## Scopes and filters

- **City:** events within 15 km of the home point **[my call: 15 km]**.
- **Region:** events within 100 km.
- **Country:** all events with the selected country code.
- **Online toggle:** when on, online events appear in every scope. When off, only in-person events appear. Online events have no location, so they are shown in country scope when the toggle is on.
- **Default sort:** open for registration first, then by start date, soonest first.
- **Default visible set:** events that have not started yet and are open or closing soon. Closed events are hidden by default.

## Status and timing

- **Open:** registration open, more than 7 days left to register.
- **Closing soon:** 7 days or fewer to register **[my call: 7 days]**.
- **Closed:** registration deadline passed.
- **Unknown:** the source does not report a deadline. Shown as "Unknown" rather than guessed.
- Each card also shows days until the event.

## Country and home location

- First run: home location is Bucharest, RO.
- Country switcher: lists countries that have stored events. Switching re-centres City and Region on that country's capital **[my call]**. The user can then pick a city in that country.
- Home location can be changed in the UI; the city name is geocoded and cached.

## Refresh

- Listings refresh on every app launch, in the background, after the window opens.
- The UI shows when each source last updated, and any source that failed.
- A manual refresh button is also available.

## Interface

One page.
- Top: scope switch (City · Region · Country), country dropdown, online toggle, last-updated line with refresh button.
- Body: a card grid sorted as above.
- Cards: title, date and time in local time with timezone, format (Online / In person), city only (no street address for now), status badge with days left, prize if known, source name, and a button to the official registration page.
- Card click (light detail popup): clicking a card opens a window showing the fields the card already has (title, dates in local time with timezone, format, city, status, source names, registration link). Descriptions, prizes and organizers are not captured in v1; the rich popup is a future feature.
- Empty states: name the current scope and offer to widen it.
- Failed source: a notice that names the source and the time it failed. Other sources still show.

Design references: Luma's city and category filters and clean event cards (scope and filters), and Dev Dump's approach of linking every listing back to its original source.

## Failure cases

- Home city cannot be geocoded: show an inline error and let the user pick a city.
- A source is down or changed: the other sources still show, with a notice.
- In-person event without coordinates: kept in country scope; included in city or region only if its city text matches.
- Same hackathon from two sources: shown once, with both sources linked.
- Port 8765 in use: the app picks another port and prints it.
- No events for a country: an empty state with a refresh button.
- Event times near midnight across timezones: shown in the event's local time, with the timezone.

## Future features (parked)

1. Watchlist: add creator or organizer sites; the app checks them on each refresh.
2. Paste box: paste an event link you saw; the app adds and tracks it.
3. Saved events: save a card to a separate Saved view for events you have not decided on yet.
4. Registered vs. not registered: each event gets a status you set (not registered, registered, attended). The default view hides registered events. The sources do not reveal sign-ups, so this is manual.
5. History: registered events move to a History view once their dates have passed, with a count of past hackathons.
6. Rich detail popup: descriptions, prizes and organizers, which needs each source adapter to capture those fields.

## Decisions confirmed by the user

1. The calls marked **[my call]** are confirmed: 15 km city radius, 7-day "Closing soon" threshold, and capital-city re-centring on country switch.
2. Cards show the city only. Street addresses are not shown for now, even where a source provides one. Storing the venue text is still fine, so the full address can be shown later without re-ingesting.
