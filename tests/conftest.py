import hashlib
import struct
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import geopandas as gpd
import pytest
from shapely.geometry import LineString, box

from pyhydrosheds import cache, catalog


def make_zip(folder, frame, stem, nested):
    folder.mkdir(parents=True)
    frame.to_file(folder / f"{stem}.shp")
    # HydroSHEDS ships .sbn index files, and GDAL rejects some of them. This one
    # has a valid header and an impossible node size.
    header = struct.pack(">ii20xi", 9994, -400, len(frame)).ljust(100, b"\0")
    (folder / f"{stem}.sbn").write_bytes(header + struct.pack(">ii", 1, 3) + b"\0" * 64)
    path = folder / "out.zip"
    with zipfile.ZipFile(path, "w") as z:
        for f in folder.glob(f"{stem}.*"):
            z.write(f, f"{stem}_shp/{f.name}" if nested else f.name)
    return path.read_bytes()


class Server:
    """A stand-in for data.hydrosheds.org that can misbehave."""

    def __init__(self):
        self.files, self.requests, self.fault = {}, [], None
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                outer.requests.append(self.path)
                body = outer.files.get(self.path)
                if body is None:
                    return self.send_error(404)
                sha = hashlib.sha1(body).hexdigest()
                if outer.fault == "checksum":
                    sha = "0" * 40
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("x-bz-content-sha1", sha)
                self.end_headers()
                self.wfile.write(body[: len(body) // 2] if outer.fault == "drop" else body)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()


@pytest.fixture
def server(tmp_path, monkeypatch):
    s = Server()
    monkeypatch.setattr(catalog, "BASE_URL", f"http://127.0.0.1:{s.http.server_port}")
    monkeypatch.setattr(cache, "_override", tmp_path / "cache")

    # Three 10-degree squares side by side, and a river through the first two.
    squares = gpd.GeoDataFrame(
        {"HYBAS_ID": [1, 2, 3], "SUB_AREA": [10.0, 20.0, 30.0]},
        geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10), box(20, 0, 30, 10)],
        crs="EPSG:4326",
    )
    far = squares.assign(HYBAS_ID=[4, 5, 6]).set_geometry(squares.translate(-100))
    lines = gpd.GeoDataFrame(
        {"HYRIV_ID": [1, 2], "LENGTH_KM": [1.5, 2.5]},
        geometry=[LineString([(1, 5), (9, 5)]), LineString([(11, 5), (19, 5)])],
        crs="EPSG:4326",
    )
    std = "/HydroBASINS/standard/hybas_{}_lev06_v1c.zip"
    s.files = {
        std.format("eu"): make_zip(tmp_path / "eu", squares, "hybas_eu", False),
        std.format("sa"): make_zip(tmp_path / "sa", far, "hybas_sa", False),
        "/HydroBASINS/customized_with_lakes/hybas_lake_eu_lev06_v1c.zip": make_zip(
            tmp_path / "lake", squares.iloc[:1], "hybas_lake_eu", False
        ),
        "/HydroRIVERS/HydroRIVERS_v10_eu_shp.zip": make_zip(
            tmp_path / "riv", lines, "HydroRIVERS_v10_eu", True
        ),
    }
    yield s
    s.http.shutdown()
    s.http.server_close()
