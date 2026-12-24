"""Small real downloads. Run with: pytest -m network"""

import pytest

import pyhydrosheds as hs

pytestmark = pytest.mark.network


@pytest.fixture(autouse=True)
def fresh_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PYHYDROSHEDS_CACHE", str(tmp_path))


def test_real_basins():
    out = hs.basins("greenland", 3, progress=False)
    assert len(out) > 0 and out.crs.to_epsg() == 4326
    assert {"HYBAS_ID", "NEXT_DOWN", "SUB_AREA", "UP_AREA", "PFAF_ID"} <= set(out.columns)
    assert len(hs.basins("greenland", 3, lakes=True, progress=False)) > 0


def test_real_rivers():
    area = (-52, 66, -50, 67)
    out = hs.rivers("greenland", bbox=area, progress=False)
    assert len(out) > 0
    assert {"HYRIV_ID", "LENGTH_KM", "ORD_STRA", "HYBAS_L12"} <= set(out.columns)
