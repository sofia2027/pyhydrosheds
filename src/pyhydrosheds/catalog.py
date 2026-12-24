"""Which files HydroSHEDS publishes, and where. No network access here."""

from __future__ import annotations

import operator
from collections.abc import Iterable

BASE_URL = "https://data.hydrosheds.org/file"

#: Region name -> the two-letter code HydroSHEDS uses in its file names.
REGIONS = {
    "africa": "af",
    "arctic": "ar",
    "asia": "as",
    "australasia": "au",
    "europe": "eu",
    "greenland": "gr",
    "north_america": "na",
    "south_america": "sa",
    "siberia": "si",
}

_ALIASES = {
    "australia": "au",
    "europe_and_middle_east": "eu",
    "middle_east": "eu",
    "north_and_central_america": "na",
    "central_america": "na",
}


def region_codes(region: str | Iterable[str]) -> list[str]:
    """Turn region names into file codes, without duplicates."""
    names = [region] if isinstance(region, str) else list(region)
    if not names:
        raise ValueError("Give at least one region.")
    codes: list[str] = []
    for name in names:
        key = "_".join(str(name).lower().replace("-", " ").replace("_", " ").split())
        if key == "global":
            found = list(REGIONS.values())
        elif key in REGIONS:
            found = [REGIONS[key]]
        elif key in _ALIASES:
            found = [_ALIASES[key]]
        elif key in REGIONS.values():
            found = [key]
        else:
            raise ValueError(
                f"Unknown region {name!r}. Choose from: {', '.join(REGIONS)}, "
                "or 'global' for all of them."
            )
        codes += [c for c in found if c not in codes]
    return codes


def check_level(level: int) -> int:
    message = f"level must be a whole number from 1 (broadest) to 12 (finest), not {level!r}."
    if isinstance(level, bool):
        raise ValueError(message)
    try:
        value = operator.index(level)
    except TypeError:
        raise ValueError(message) from None
    if not 1 <= value <= 12:
        raise ValueError(message)
    return value


def basins_url(code: str, level: int, lakes: bool) -> str:
    folder, prefix = (
        ("customized_with_lakes", "hybas_lake") if lakes else ("standard", "hybas")
    )
    return f"{BASE_URL}/HydroBASINS/{folder}/{prefix}_{code}_lev{level:02d}_v1c.zip"


def rivers_url(code: str) -> str:
    return f"{BASE_URL}/HydroRIVERS/HydroRIVERS_v10_{code}_shp.zip"
