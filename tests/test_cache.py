import pytest

import pyhydrosheds as hs
from pyhydrosheds import cache


def test_downloads_only_once(server):
    hs.basins("europe", 6, progress=False)
    hs.basins("europe", 6, progress=False)
    assert len(server.requests) == 1


@pytest.mark.parametrize("fault", ["drop", "checksum"])
def test_failed_download_leaves_nothing_and_can_be_retried(server, fault):
    server.fault = fault
    with pytest.raises(hs.DownloadError):
        hs.basins("europe", 6, progress=False)
    assert list(hs.cache_dir().iterdir()) == []
    server.fault = None
    assert len(hs.basins("europe", 6, progress=False)) == 3


def test_missing_file_and_non_zip(server):
    with pytest.raises(hs.DownloadError, match="404"):
        hs.basins("asia", 6, progress=False)
    server.files["/HydroBASINS/standard/hybas_as_lev06_v1c.zip"] = b"<html>maintenance</html>"
    with pytest.raises(hs.DownloadError, match="zip"):
        hs.basins("asia", 6, progress=False)
    assert list(hs.cache_dir().iterdir()) == []


def test_cache_location(monkeypatch, tmp_path):
    monkeypatch.setattr(cache, "_override", None)
    monkeypatch.setenv(cache.ENV_VAR, str(tmp_path / "env"))
    assert hs.cache_dir() == tmp_path / "env"
    hs.set_cache_dir(tmp_path / "set")
    assert hs.cache_dir() == tmp_path / "set"
    hs.set_cache_dir(None)
    assert hs.cache_dir() == tmp_path / "env"
