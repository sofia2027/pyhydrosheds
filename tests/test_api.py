import geopandas as gpd
import pytest
from shapely.geometry import Point, box

import pyhydrosheds as hs


def basins(**kw):
    return hs.basins(**{"region": "europe", "level": 6, "progress": False, **kw})


def test_whole_region(server):
    out = basins()
    assert isinstance(out, gpd.GeoDataFrame)
    assert out.crs.to_epsg() == 4326
    assert list(out.HYBAS_ID) == [1, 2, 3]


def test_lakes_version(server):
    assert len(basins(lakes=True)) == 1


def test_several_regions(server):
    out = basins(region=["europe", "south_america"])
    assert list(out.HYBAS_ID) == [1, 2, 3, 4, 5, 6]
    assert list(out.index) == list(range(6))
    assert out.crs.to_epsg() == 4326


def test_bbox_keeps_whole_basins(server):
    out = basins(bbox=(5, 2, 12, 4))
    assert list(out.HYBAS_ID) == [1, 2]
    assert out.area.sum() == pytest.approx(200)


def test_exact_cuts_at_the_edge(server):
    out = basins(bbox=(5, 2, 12, 4), exact=True)
    assert list(out.HYBAS_ID) == [1, 2]
    assert tuple(out.total_bounds) == (5, 2, 12, 4)


def test_exact_drops_edge_only_contact(server):
    out = basins(bbox=(2, 2, 10, 4), exact=True)
    assert set(out.geom_type) == {"Polygon"}
    assert list(out.HYBAS_ID) == [1]


def test_clip_follows_the_shape_not_its_box(server):
    corners = gpd.GeoSeries([box(1, 1, 2, 2), box(25, 1, 26, 2)], crs="EPSG:4326")
    assert list(basins(clip=corners).HYBAS_ID) == [1, 3]


def test_clip_is_reprojected(server):
    area = gpd.GeoDataFrame(geometry=[box(12, 2, 14, 4)], crs="EPSG:4326").to_crs(3857)
    assert list(basins(clip=area).HYBAS_ID) == [2]
    assert list(basins(clip=box(12, 2, 14, 4)).HYBAS_ID) == [2]


def test_rivers(server):
    out = hs.rivers("europe", bbox=(0, 0, 5, 10), progress=False)
    assert list(out.HYRIV_ID) == [1]
    assert out.total_bounds[2] == 9
    cut = hs.rivers("europe", bbox=(0, 0, 5, 10), exact=True, progress=False)
    assert cut.total_bounds[2] == 5


def test_area_outside_region_warns(server):
    with pytest.warns(UserWarning, match="Nothing in the chosen region"):
        out = basins(bbox=(50, 50, 51, 51))
    assert out.empty and "HYBAS_ID" in out and out.crs.to_epsg() == 4326
    with pytest.warns(UserWarning):
        assert basins(region=["europe", "south_america"], bbox=(50, 50, 51, 51)).empty


@pytest.mark.parametrize(
    "kw, message",
    [
        ({"bbox": (12, 2, 5, 4)}, "west < east"),
        ({"bbox": (1, 2, 3)}, "four numbers"),
        ({"bbox": (0, 0, float("nan"), 4)}, "missing"),
        ({"bbox": (500000, 4000000, 600000, 4100000)}, "degrees"),
        ({"clip": box(500000, 4000000, 600000, 4100000)}, "degrees"),
        ({"clip": gpd.GeoSeries([box(0, 0, 1, 1)])}, "no coordinate system"),
        ({"clip": Point(1, 1)}, "at least one polygon"),
        ({"clip": gpd.GeoSeries([], crs="EPSG:4326")}, "at least one polygon"),
        ({"bbox": (0, 0, 1, 1), "clip": box(0, 0, 1, 1)}, "not both"),
        ({"exact": True}, "needs an area"),
    ],
)
def test_bad_areas_fail_before_downloading(server, kw, message):
    with pytest.raises(ValueError, match=message):
        basins(**kw)
    assert server.requests == []


def test_clip_wrong_type(server):
    with pytest.raises(TypeError, match="GeoDataFrame"):
        basins(clip="area.shp")


def test_geojson_round_trip(server, tmp_path):
    basins().to_file(tmp_path / "b.geojson", driver="GeoJSON")
    assert len(gpd.read_file(tmp_path / "b.geojson")) == 3


def test_citation(capsys):
    hs.citation()
    text = capsys.readouterr().out
    assert "World Wildlife Fund" in text and "10.1002/hyp.9740" in text
