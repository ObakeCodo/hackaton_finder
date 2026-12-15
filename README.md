# Hackathon Finder

A local app that lists hackathons open for registration in your city, region or country. Run it from a terminal and it opens a dashboard in your browser.

It reads public listings from Devpost (and Luma and MLH once those sources are added). Nothing is sent anywhere else, and everything is stored on your computer.

## Install

You need Python 3.12 or newer. Install with [pipx](https://pipx.pypa.io/) so the app gets its own environment:

```
pipx install path\to\hackfind-0.1.0-py3-none-any.whl
```

To build the wheel yourself, see **Build from source** below.

## Run

```
hackfind
```

The dashboard opens at `http://127.0.0.1:8765`. If that port is busy, the app uses the next free port and prints it. Press Ctrl+C in the terminal to stop.

Other commands:

- `hackfind refresh` fetches every source once and exits.
- `hackfind set-location "Cluj-Napoca" --country RO` changes your home city.

Data is stored in `~/.local/share/hackfind` (on Windows, `C:\Users\<you>\.local\share\hackfind`). Set `XDG_DATA_HOME` to move it.

## Build from source

The frontend is built into the Python package, so build it first:

```
cd frontend
npm ci
npm run build          # writes into src/hackfind/static/
cd ..
python -m build        # writes dist/hackfind-0.1.0-py3-none-any.whl
```

Run the tests with:

```
python -m pytest
cd frontend && npm test -- --run
```

## Sources

| Source | Status |
| --- | --- |
| Devpost | Included |
| Luma | Planned |
| MLH | Planned |

## Limits

- The registration deadline for Devpost events is the end of the submission period, which can differ from the registration close.
- Cards show the city only, not the street address.
