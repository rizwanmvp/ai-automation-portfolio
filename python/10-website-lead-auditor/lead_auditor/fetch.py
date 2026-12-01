"""Homepage fetchers: a polite live HTTP fetcher and an offline fixture fetcher for demos/tests."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

import httpx

USER_AGENT = "Mozilla/5.0 (compatible; WebsiteLeadAuditor/1.0; homepage audit, one request per site)"
MAX_BYTES = 5_000_000

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class PageFetch:
    url: str
    final_url: str
    status: int | None
    html: str
    size_bytes: int
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.status is not None and self.status < 400

    @property
    def https(self) -> bool:
        return urlparse(self.final_url).scheme == "https"


class Fetcher(Protocol):
    async def fetch(self, url: str) -> PageFetch: ...


def normalise_url(url: str) -> str:
    url = url.strip()
    return url if "://" in url else f"https://{url}"


def host_of(url: str) -> str:
    return (urlparse(normalise_url(url)).hostname or "").removeprefix("www.")


class HttpFetcher:
    """One GET per site, redirects followed, size-capped; falls back to http:// if https fails."""

    def __init__(self, client: httpx.AsyncClient | None = None, timeout: float = 15.0) -> None:
        self._client = client or httpx.AsyncClient(
            follow_redirects=True, timeout=timeout, headers={"User-Agent": USER_AGENT}
        )

    async def fetch(self, url: str) -> PageFetch:
        url = normalise_url(url)
        result = await self._get(url)
        if result.error and url.startswith("https://"):
            fallback = await self._get("http://" + url.removeprefix("https://"))
            if fallback.ok:
                log.info("%s: https failed, site answers on plain http", host_of(url))
                return fallback
        return result

    async def _get(self, url: str) -> PageFetch:
        started = time.perf_counter()
        try:
            response = await self._client.get(url)
        except httpx.HTTPError as exc:
            return PageFetch(url, url, None, "", 0, f"{type(exc).__name__}: {str(exc)[:120]}")
        body = response.content[:MAX_BYTES]
        log.debug("%s -> %s in %.0f ms", url, response.status_code, (time.perf_counter() - started) * 1000)
        error = None if response.status_code < 400 else f"HTTP {response.status_code}"
        return PageFetch(url, str(response.url), response.status_code,
                         body.decode(response.encoding or "utf-8", errors="replace"), len(body), error)

    async def aclose(self) -> None:
        await self._client.aclose()


class FixtureFetcher:
    """Serves saved HTML from samples/html/<host>.html. No network at all."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    async def fetch(self, url: str) -> PageFetch:
        url = normalise_url(url)
        path = self.folder / f"{host_of(url)}.html"
        if not path.is_file():
            return PageFetch(url, url, None, "", 0, "ConnectError: host did not respond (demo fixture missing)")
        raw = path.read_bytes()
        return PageFetch(url, url, 200, raw.decode("utf-8"), len(raw))

    async def aclose(self) -> None:
        return None
