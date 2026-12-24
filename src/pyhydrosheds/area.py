"""Check the area a user asked for, and apply it."""

from __future__ import annotations

import math

import geopandas as gpd
import shapely
from shapely.geometry.base import BaseGeometry

CRS = "EPSG:4326"


def resolve(bbox=None, clip=None) -> BaseGeometry | None:
    """Turn ``bbox`` or ``clip`` into one polygon in longitude/latitude."""
    if bbox is not None and clip is not None:
        raise ValueError("Give either bbox or clip, not both.")
    if bbox is not None:
        return _from_bbox(bbox)
    if clip is not None:
        return _from_clip(clip)
    return None


def _from_bbox(bbox) -> BaseGeometry:
    try:
        west, south, east, north = (float(v) for v in bbox)
    except (TypeError, ValueError):
        raise ValueError("bbox must be four numbers: (west, south, east, north).") from None
    if not all(math.isfinite(v) for v in (west, south, east, north)):
        raise ValueError("bbox must not contain missing or infinite values.")
    if west >= east or south >= north:
        raise ValueError(
            f"bbox must be (west, south, east, north) with west < east and "
            f"south < north, not {tuple(bbox)}."
        )
    area = shapely.box(west, south, east, north)
    _check_degrees(area, "bbox")
    return area


def _from_clip(clip) -> BaseGeometry:
    if isinstance(clip, (gpd.GeoDataFrame, gpd.GeoSeries)):
        if clip.crs is None:
            raise ValueError(
                "clip has no coordinate system. Set it first, "
                "for example clip.set_crs('EPSG:4326')."
            )
        shapes = clip.geometry.to_crs(CRS)
        area = shapely.union_all(shapely.make_valid(shapes.dropna().to_numpy()))
    elif isinstance(clip, BaseGeometry):
        area = shapely.make_valid(clip)
    else:
        raise TypeError(
            "clip must be a GeoDataFrame, a GeoSeries or a shapely polygon, "
            f"not {type(clip).__name__}."
        )
    if area.is_empty or area.area == 0:
        raise ValueError("clip must contain at least one polygon.")
    _check_degrees(area, "clip")
    return area


def _check_degrees(area: BaseGeometry, name: str) -> None:
    west, south, east, north = area.bounds
    if west < -180 or east > 180 or south < -90 or north > 90:
        raise ValueError(
            f"{name} must be in degrees of longitude and latitude. For other "
            "coordinates, pass clip as a GeoDataFrame that has its coordinate system set."
        )


def select(frame: gpd.GeoDataFrame, area: BaseGeometry, exact: bool) -> gpd.GeoDataFrame:
    """Keep features touching ``area``; with ``exact``, also cut them at its edge."""
    rows = frame.sindex.query(area, predicate="intersects", sort=True)
    kept = frame.iloc[rows]
    if exact and len(kept):
        kept = kept.set_geometry(kept.geometry.make_valid())
        kept = gpd.clip(kept, area, keep_geom_type=True).sort_index()
    return kept
