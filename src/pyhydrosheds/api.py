"""The functions users call."""

from __future__ import annotations

import warnings
import zipfile
from collections.abc import Iterable
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio

from . import area as _area
from . import cache, catalog

_ATTRIBUTION = """\
This product [your product name] incorporates data from the HydroSHEDS version 1 \
database which is © World Wildlife Fund, Inc. (2006-2022) and has been used herein \
under license. WWF has not evaluated the data as altered and incorporated within \
[your product name], and therefore gives no warranty regarding its accuracy, \
completeness, currency or suitability for any particular purpose. Portions of the \
HydroSHEDS v1 database incorporate data which are the intellectual property rights \
of © USGS (2006-2008), NASA (2000-2005), ESRI (1992-1998), CIAT (2004-2006), \
UNEP-WCMC (1993), WWF (2004), Commonwealth of Australia (2007), and Her Royal \
Majesty and the British Crown and are used under license. The HydroSHEDS v1 \
database and more information are available at https://www.hydrosheds.org.

Cite HydroBASINS and HydroRIVERS as:
Lehner, B., Grill, G. (2013). Global river hydrography and network routing: \
baseline data and new approaches to study the world's large river systems. \
Hydrological Processes, 27(15): 2171-2186. https://doi.org/10.1002/hyp.9740

Cite the HydroSHEDS version 1 database as:
Lehner, B., Verdin, K., Jarvis, A. (2008). New global hydrography derived from \
spaceborne elevation data. Eos, Transactions, AGU, 89(10): 93-94."""


def basins(
    region: str | Iterable[str],
    level: int,
    *,
    lakes: bool = False,
    bbox: tuple[float, float, float, float] | None = None,
    clip=None,
    exact: bool = False,
    progress: bool = True,
) -> gpd.GeoDataFrame:
    """Load HydroBASINS sub-basin polygons.

    Parameters
    ----------
    region
        A name from ``pyhydrosheds.REGIONS``, a list of them, or ``"global"``.
    level
        1 (a few very large basins) to 12 (many small ones).
    lakes
        Use the "customized with lakes" version.
    bbox
        Keep only basins touching (west, south, east, north), in degrees.
    clip
        Keep only basins touching this GeoDataFrame, GeoSeries or shapely
        polygon. Shapely polygons must be in longitude/latitude.
    exact
        Cut shapes at the edge of the area. Columns such as SUB_AREA still
        describe the whole basin.
    progress
        Show a progress bar while downloading.
    """
    level = catalog.check_level(level)
    urls = [catalog.basins_url(c, level, lakes) for c in catalog.region_codes(region)]
    return _load(urls, bbox, clip, exact, progress)


def rivers(
    region: str | Iterable[str],
    *,
    bbox: tuple[float, float, float, float] | None = None,
    clip=None,
    exact: bool = False,
    progress: bool = True,
) -> gpd.GeoDataFrame:
    """Load HydroRIVERS river reaches. Parameters are as for :func:`basins`.

    With ``exact``, columns such as LENGTH_KM still describe the whole reach.
    """
    urls = [catalog.rivers_url(c) for c in catalog.region_codes(region)]
    return _load(urls, bbox, clip, exact, progress)


def citation() -> None:
    """Print the attribution the HydroSHEDS licence requires, and the citations."""
    print(_ATTRIBUTION)


def _load(urls, bbox, clip, exact, progress) -> gpd.GeoDataFrame:
    area = _area.resolve(bbox, clip)
    if exact and area is None:
        raise ValueError("exact=True needs an area: give bbox or clip as well.")
    frames = []
    for url in urls:
        frame = _read(cache.fetch(url, progress), area)
        frames.append(frame if area is None else _area.select(frame, area, exact))
    filled = [f for f in frames if len(f)] or frames[:1]
    result = pd.concat(filled, ignore_index=True)
    if area is not None and result.empty:
        warnings.warn(
            "Nothing in the chosen region touches this area. "
            "Check the region, and that coordinates are (longitude, latitude).",
            stacklevel=3,
        )
    return result


def _read(path: Path, area) -> gpd.GeoDataFrame:
    # The shapefile sits at the top of some archives and in a folder in others.
    with zipfile.ZipFile(path) as archive:
        inner = next(n for n in archive.namelist() if n.lower().endswith(".shp"))
    source = f"zip://{path.as_posix()}!{inner}"
    if area is None:
        return pyogrio.read_dataframe(source)
    # Asking GDAL for a bbox makes it use the .sbn index files in the archives,
    # and it rejects some of them (Europe's rivers), so compare bounds here.
    fids, (xmin, ymin, xmax, ymax) = pyogrio.read_bounds(source)
    west, south, east, north = area.bounds
    near = (xmin <= east) & (xmax >= west) & (ymin <= north) & (ymax >= south)
    if near.all():
        return pyogrio.read_dataframe(source)
    if not near.any():
        return pyogrio.read_dataframe(source, max_features=1).iloc[:0]
    return pyogrio.read_dataframe(source, fids=fids[near])
