"""ISO 3166-1 alpha-2 country codes with English names.

Curated list: Europe plus a few common destinations. Extend as needed.
"""

from __future__ import annotations

COUNTRY_NAMES: dict[str, str] = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CH": "Switzerland",
    "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark",
    "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France",
    "GB": "United Kingdom", "GR": "Greece", "HR": "Croatia", "HU": "Hungary",
    "IE": "Ireland", "IS": "Iceland", "IT": "Italy", "LT": "Lithuania",
    "LU": "Luxembourg", "LV": "Latvia", "MD": "Moldova", "ME": "Montenegro",
    "MK": "North Macedonia", "MT": "Malta", "NL": "Netherlands", "NO": "Norway",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "RS": "Serbia",
    "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia", "TR": "Türkiye",
    "UA": "Ukraine", "US": "United States", "CA": "Canada", "MX": "Mexico",
    "BR": "Brazil", "IN": "India", "JP": "Japan", "SG": "Singapore",
    "AE": "United Arab Emirates", "AU": "Australia",
}


def country_name(code: str) -> str | None:
    return COUNTRY_NAMES.get(code.upper())
