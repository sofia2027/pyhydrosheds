"""Download each file once and keep it."""

from __future__ import annotations

import hashlib
import os
import ssl
import tempfile
import zipfile
from pathlib import Path

import platformdirs
import requests
import truststore
from requests.adapters import HTTPAdapter
from tqdm.auto import tqdm
from urllib3.util.retry import Retry

ENV_VAR = "PYHYDROSHEDS_CACHE"
_override: Path | None = None


class DownloadError(RuntimeError):
    """A HydroSHEDS file could not be downloaded."""


class _SystemTrustAdapter(HTTPAdapter):
    """Verify certificates against the operating system's trust store.

    Company networks often re-sign traffic with a certificate that only the
    operating system knows about. Verification stays fully on.
    """

    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        return super().init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, proxy, **kwargs):
        kwargs["ssl_context"] = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        return super().proxy_manager_for(proxy, **kwargs)


def cache_dir() -> Path:
    """The folder downloaded files are kept in."""
    if _override is not None:
        return _override
    if os.environ.get(ENV_VAR):
        return Path(os.environ[ENV_VAR]).expanduser()
    return Path(platformdirs.user_cache_dir("pyhydrosheds", appauthor=False))


def set_cache_dir(path: str | os.PathLike | None) -> None:
    """Keep downloads in ``path`` for this session. ``None`` restores the default."""
    global _override
    _override = None if path is None else Path(path).expanduser()


def fetch(url: str, progress: bool = True) -> Path:
    """Return the local copy of ``url``, downloading it if needed."""
    folder = cache_dir()
    name = url.rsplit("/", 1)[-1]
    target = folder / name
    if target.exists():
        return target

    folder.mkdir(parents=True, exist_ok=True)
    handle, part_name = tempfile.mkstemp(prefix=name, suffix=".part", dir=folder)
    part = Path(part_name)
    try:
        with os.fdopen(handle, "wb") as out:
            _download(url, out, name, progress)
        if not zipfile.is_zipfile(part):
            raise DownloadError(f"{url} did not return a zip file. Try again later.")
        try:
            os.replace(part, target)
        except PermissionError:
            # Windows: another process finished first and has the file open.
            if not target.exists():
                raise
    finally:
        part.unlink(missing_ok=True)
    return target


def _download(url: str, out, name: str, progress: bool) -> None:
    digest = hashlib.sha1()
    retry = Retry(total=3, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504])
    try:
        with requests.Session() as session:
            session.mount("https://", _SystemTrustAdapter(max_retries=retry))
            with session.get(url, stream=True, timeout=(15, 60)) as response:
                response.raise_for_status()
                total = int(response.headers.get("Content-Length", 0)) or None
                with tqdm(
                    total=total, unit="B", unit_scale=True, desc=name, disable=not progress
                ) as bar:
                    for chunk in response.iter_content(1 << 20):
                        out.write(chunk)
                        digest.update(chunk)
                        bar.update(len(chunk))
                expected = response.headers.get("x-bz-content-sha1", "")
    except requests.RequestException as error:
        raise DownloadError(f"Could not download {url}: {error}") from error
    # The server sends a 40-character SHA-1; other values mean "not available".
    if len(expected) == 40 and digest.hexdigest() != expected.lower():
        raise DownloadError(f"{name} arrived damaged (checksum mismatch). Try again.")
