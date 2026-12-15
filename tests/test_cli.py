import socket
import threading

from hackfind import cli
from hackfind.db import get_session
from hackfind.geo import GeoResult
from hackfind.models import HomeLocation


class StubAdapter:
    name = "stub"

    def __init__(self, called: threading.Event | None = None):
        self.called = called

    def fetch(self, client):
        if self.called is not None:
            self.called.set()
        return []


def listening_serve(release: threading.Event, served: list | None = None):
    """A fake server: it listens on the port so the browser opener can connect."""

    def serve(app, port):
        if served is not None:
            served.append(port)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", port))
        sock.listen()
        try:
            release.wait(5)
        finally:
            sock.close()

    return serve


def test_refresh_command_exits_zero_with_stub_adapter(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert cli.main(["refresh"], adapters=[StubAdapter()]) == 0


def test_busy_port_is_skipped_and_printed(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    busy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    busy.bind(("127.0.0.1", 0))
    busy.listen()
    taken = busy.getsockname()[1]
    served: list[int] = []
    try:
        code = cli.main(
            ["--port", str(taken)],
            adapters=[],
            serve=lambda app, port: served.append(port),
            opener=lambda url: None,
        )
    finally:
        busy.close()
    assert code == 0
    assert served and served[0] != taken
    assert f"Port {taken} is busy; using {served[0]}." in capsys.readouterr().out


def test_run_opens_browser_once_server_listens(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    release = threading.Event()
    opened: list[str] = []

    def opener(url):
        opened.append(url)
        release.set()

    served: list[int] = []
    cli.main(
        [],
        adapters=[],
        serve=listening_serve(release, served),
        opener=opener,
    )
    assert opened == [f"http://127.0.0.1:{served[0]}"]


def test_run_triggers_refresh_at_startup(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    refreshed = threading.Event()
    release = threading.Event()

    def opener(url):
        release.set()

    cli.main(
        [],
        adapters=[StubAdapter(called=refreshed)],
        serve=listening_serve(release),
        opener=opener,
    )
    assert refreshed.wait(5)


def test_set_location_updates_home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(
        cli.Geocoder,
        "geocode",
        lambda self, query, country: GeoResult("Cluj-Napoca, Romania", "RO", 46.77, 23.59),
    )
    assert cli.main(["set-location", "Cluj-Napoca", "--country", "ro"]) == 0
    home = get_session().get(HomeLocation, 1)
    assert home.display_name == "Cluj-Napoca, Romania"
    assert home.country_code == "RO"
