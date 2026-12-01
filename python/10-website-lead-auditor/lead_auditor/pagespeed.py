"""Optional Google PageSpeed Insights lookup (mobile performance score). Skips quietly without a key."""

from __future__ import annotations

import logging

import httpx

PSI_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

log = logging.getLogger(__name__)


async def mobile_performance(client: httpx.AsyncClient, url: str, api_key: str | None) -> int | None:
    """Return the Lighthouse mobile performance score 0-100, or None if unavailable."""
    if not api_key:
        return None
    params = {"url": url, "key": api_key, "strategy": "mobile", "category": "performance"}
    try:
        response = await client.get(PSI_URL, params=params, timeout=90.0)
        response.raise_for_status()
        score = response.json()["lighthouseResult"]["categories"]["performance"]["score"]
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
        log.warning("PageSpeed skipped for %s: %s", url, type(exc).__name__)
        return None
    return round(float(score) * 100) if score is not None else None
