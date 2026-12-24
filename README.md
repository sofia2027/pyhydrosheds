# pyhydrosheds

Load [HydroBASINS](https://www.hydrosheds.org/products/hydrobasins) and
[HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers) into Python with one call.

```python
import pyhydrosheds as hs

basins = hs.basins(region="europe", level=6)
rivers = hs.rivers(region="europe", bbox=(19, 39, 21, 43))
```

Each call returns a GeoDataFrame, ready to plot, analyse or save:

```python
basins.to_file("basins.geojson", driver="GeoJSON")
```

This is an unofficial package, not affiliated with HydroSHEDS or WWF.

## Install

```
pip install pyhydrosheds
```

Needs Python 3.10 or newer.

## Choosing an area

**Region** (required): `africa`, `arctic`, `asia`, `australasia`, `europe`
(includes the Middle East), `greenland`, `north_america` (includes Central
America), `south_america`, `siberia`. Pass a list for several, or `"global"`
for all nine.

**Level** (basins only): 1 for a few very large basins, up to 12 for many small ones.

**Clipping** (optional): a box in degrees, or your own polygon.

```python
hs.rivers("europe", bbox=(19, 39, 21, 43))      # west, south, east, north

import geopandas

my_area = geopandas.read_file("my_area.shp")
hs.basins("europe", level=8, clip=my_area)      # any coordinate system
```

Basins and rivers that touch the area are kept whole, so published values such
as `SUB_AREA` and `LENGTH_KM` stay correct. Add `exact=True` to cut them at the
edge; those columns then still describe the whole feature.

**Lakes** (basins only): `lakes=True` loads the "customized with lakes" version.

The whole region is downloaded even when you clip, because that is how
HydroSHEDS publishes the files.

## Where files are kept

Each file is downloaded once and reused. `hs.cache_dir()` shows the folder;
delete it to free the space. To move it, call `hs.set_cache_dir("D:/hydro")`
or set the `PYHYDROSHEDS_CACHE` environment variable.

## Data licence

The code is MIT licensed. The data is not: it comes from HydroSHEDS under its
own [licence](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf)
(Appendix A). It allows commercial use, requires attribution, and forbids
redistributing the data as a stand-alone product. `hs.citation()` prints the
required text.

Data version: HydroSHEDS v1.

## Development

```
pip install -e ".[test]"
pytest -m "not network"    # offline
pytest -m network          # small real downloads
```
