import numpy as np
import pytest

from pyhydrosheds import catalog


@pytest.mark.parametrize(
    "given, codes",
    [
        ("europe", ["eu"]),
        ("North America", ["na"]),
        ("south-america", ["sa"]),
        ("EU", ["eu"]),
        ("Europe and Middle East", ["eu"]),
        (["europe", "eu", "asia"], ["eu", "as"]),
        ("global", ["af", "ar", "as", "au", "eu", "gr", "na", "sa", "si"]),
    ],
)
def test_region_codes(given, codes):
    assert catalog.region_codes(given) == codes


def test_unknown_region_lists_choices():
    with pytest.raises(ValueError, match="albania.*africa.*siberia"):
        catalog.region_codes("albania")
    with pytest.raises(ValueError, match="at least one"):
        catalog.region_codes([])


@pytest.mark.parametrize("level", [0, 13, -1, 6.5, "6", None, True])
def test_bad_levels(level):
    with pytest.raises(ValueError, match="1 .broadest. to 12"):
        catalog.check_level(level)


def test_numpy_level():
    assert catalog.check_level(np.int64(6)) == 6


def test_urls_match_the_published_links():
    base = "https://data.hydrosheds.org/file"
    assert catalog.basins_url("eu", 6, False) == f"{base}/HydroBASINS/standard/hybas_eu_lev06_v1c.zip"
    assert (
        catalog.basins_url("gr", 12, True)
        == f"{base}/HydroBASINS/customized_with_lakes/hybas_lake_gr_lev12_v1c.zip"
    )
    assert catalog.rivers_url("gr") == f"{base}/HydroRIVERS/HydroRIVERS_v10_gr_shp.zip"
