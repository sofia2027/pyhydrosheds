"""Load HydroBASINS and HydroRIVERS (HydroSHEDS v1) into GeoDataFrames.

Unofficial: not affiliated with HydroSHEDS or WWF.
"""

from .api import basins, citation, rivers
from .cache import DownloadError, cache_dir, set_cache_dir
from .catalog import REGIONS

__version__ = "0.1.1"
__all__ = [
    "REGIONS",
    "DownloadError",
    "basins",
    "cache_dir",
    "citation",
    "rivers",
    "set_cache_dir",
]
