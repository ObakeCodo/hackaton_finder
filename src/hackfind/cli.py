"""Command line entry point: run the dashboard, refresh sources, set the home location."""

from __future__ import annotations

import argparse
import socket
import sys
import threading
import time
import webbrowser
from typing import Callable, Sequence

import httpx
import uvicorn

from hackfind import config
from hackfind.api import create_app
from hackfind.db import get_session
from hackfind.geo import Geocoder
from hackfind.ingest import run_refresh
from hackfind.models import HomeLocation
from hackfind.sources.base import SourceAdapter
from hackfind.sources.devpost import DevpostAdapter

Serve = Callable[[object, int], None]
Opener = Callable[[str], object]


def default_adapters() -> list[SourceAdapter]:
    return [DevpostAdapter()]


def _client() -> httpx.Client:
    return httpx.Client(timeout=20.0, headers={"User-Agent": config.USER_AGENT})


def pick_port(preferred: int, attempts: int = 20) -> int:
    """Return the first free port from ``preferred`` upwards on localhost."""
    for port in range(preferred, preferred + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((config.HOST, port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"No free port found from {preferred}.")


def _serve(app: object, port: int) -> None:
    uvicorn.run(app, host=config.HOST, port=port, log_level="warning")


def _open_when_ready(url: str, port: int, opener: Opener, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            if sock.connect_ex((config.HOST, port)) == 0:
                opener(url)
                return
        time.sleep(0.1)


def _refresh_in_background(adapters: list[SourceAdapter]) -> None:
    try:
        session = get_session()
        with _client() as http:
            run_refresh(session, adapters, Geocoder(session, http), http)
        session.close()
    except Exception as exc:  # never let a refresh failure stop the server
        print(f"Refresh failed: {exc}", file=sys.stderr)


def _cmd_run(port: int, adapters: list[SourceAdapter], serve: Serve, opener: Opener) -> int:
    chosen = pick_port(port)
    if chosen != port:
        print(f"Port {port} is busy; using {chosen}.")
    url = f"http://{config.HOST}:{chosen}"
    print(f"Hackathon Finder running at {url}  (Ctrl+C to stop)")
    threading.Thread(target=_refresh_in_background, args=(adapters,), daemon=True).start()
    threading.Thread(target=_open_when_ready, args=(url, chosen, opener), daemon=True).start()
    serve(create_app(adapters=adapters), chosen)
    return 0


def _cmd_refresh(adapters: list[SourceAdapter]) -> int:
    session = get_session()
    with _client() as http:
        report = run_refresh(session, adapters, Geocoder(session, http), http)
    session.close()
    for source in report.sources:
        status = f"{source.count} events" if source.ok else f"failed: {source.error}"
        print(f"{source.source}: {status}")
    return 0


def _cmd_set_location(query: str, country: str | None) -> int:
    session = get_session()
    with _client() as http:
        geo = Geocoder(session, http).geocode(query, country.upper() if country else None)
    if geo is None:
        print(f'Could not find "{query}". Try another spelling.', file=sys.stderr)
        session.close()
        return 1
    home = session.get(HomeLocation, 1) or HomeLocation(id=1)
    home.display_name, home.country_code = geo.display_name, geo.country_code
    home.lat, home.lng = geo.lat, geo.lng
    session.add(home)
    session.commit()
    session.close()
    print(f"Home set to {geo.display_name}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hackfind", description="Local hackathon finder.")
    parser.add_argument("--port", type=int, default=config.DEFAULT_PORT, help="preferred port (default 8765)")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("run", help="start the dashboard (default)")
    sub.add_parser("refresh", help="fetch all sources once and exit")
    location = sub.add_parser("set-location", help="set the home city")
    location.add_argument("query")
    location.add_argument("--country", help="ISO alpha-2 code, e.g. RO")
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    adapters: Sequence[SourceAdapter] | None = None,
    serve: Serve = _serve,
    opener: Opener = webbrowser.open,
) -> int:
    args = build_parser().parse_args(argv)
    sources = list(adapters) if adapters is not None else default_adapters()
    command = args.command or "run"
    if command == "refresh":
        return _cmd_refresh(sources)
    if command == "set-location":
        return _cmd_set_location(args.query, args.country)
    return _cmd_run(args.port, sources, serve, opener)


if __name__ == "__main__":
    raise SystemExit(main())
