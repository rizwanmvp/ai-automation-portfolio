"""Concurrent audit of a lead list: fetch -> detect -> (PageSpeed) -> score -> AI opener."""

from __future__ import annotations

import asyncio
import csv
import logging
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from .detect import TechProfile, detect
from .fetch import Fetcher, host_of, normalise_url
from .gemini_client import AsyncJSONLLM
from .outreach import write_opener
from .pagespeed import mobile_performance
from .scoring import find_gaps, opportunity_score, tier

USES_CATEGORIES = ("email_marketing", "reviews", "chat")
LLM_CONCURRENCY = 2  # stay friendly with free-tier rate limits

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Lead:
    company: str
    url: str


@dataclass
class Audit:
    company: str
    url: str
    reachable: bool
    https: bool = False
    profile: TechProfile = field(default_factory=TechProfile)
    pagespeed: int | None = None
    score: float = 0.0
    tier: str = "Cold"
    gaps: list[str] = field(default_factory=list)
    opener: str = ""
    error: str = ""


def load_leads(path: Path) -> list[Lead]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if "url" not in (reader.fieldnames or []):
            raise ValueError("Lead CSV needs a 'url' column (optional: 'company')")
        leads = [
            Lead((row.get("company") or "").strip() or host_of(row["url"]), normalise_url(row["url"]))
            for row in reader
            if (row.get("url") or "").strip()
        ]
    seen: set[str] = set()
    unique = [lead for lead in leads if not (host_of(lead.url) in seen or seen.add(host_of(lead.url)))]
    if len(unique) < len(leads):
        log.info("Removed %d duplicate domain(s)", len(leads) - len(unique))
    return unique


@dataclass
class AuditContext:
    fetcher: Fetcher
    llm: AsyncJSONLLM
    http: httpx.AsyncClient | None = None  # only needed for PageSpeed
    pagespeed_key: str | None = None
    llm_gate: asyncio.Semaphore = field(default_factory=lambda: asyncio.Semaphore(LLM_CONCURRENCY))


async def audit_one(lead: Lead, ctx: AuditContext) -> Audit:
    page = await ctx.fetcher.fetch(lead.url)
    if not page.ok:
        log.warning("%s: unreachable (%s)", lead.company, page.error)
        return Audit(lead.company, lead.url, False, gaps=["Site unreachable - verify the URL"], error=page.error or "")
    profile = detect(page.html, page.size_bytes)
    speed = await mobile_performance(ctx.http, page.final_url, ctx.pagespeed_key) if ctx.http else None
    gaps = find_gaps(profile, page.https, speed)
    score = opportunity_score(gaps, profile.is_store)
    uses = [tool for cat in USES_CATEGORIES for tool in profile.tools.get(cat, [])]
    async with ctx.llm_gate:
        opener = await write_opener(ctx.llm, lead.company, profile.platform, uses, [g.text for g in gaps])
    log.info("%s: %s %.1f/10, %d gap(s)", lead.company, tier(score), score, len(gaps))
    return Audit(lead.company, page.final_url, True, page.https, profile, speed, score, tier(score),
                 [g.text for g in gaps], opener)


async def audit_all(leads: list[Lead], ctx: AuditContext, concurrency: int = 5) -> list[Audit]:
    gate = asyncio.Semaphore(max(1, concurrency))

    async def guarded(lead: Lead) -> Audit:
        async with gate:
            try:
                return await audit_one(lead, ctx)
            except Exception as exc:  # one bad site must never kill the batch
                log.exception("%s: audit failed", lead.company)
                return Audit(lead.company, lead.url, False, error=f"{type(exc).__name__}: {exc}")

    audits = await asyncio.gather(*(guarded(lead) for lead in leads))
    return sorted(audits, key=lambda a: (-a.score, a.company.lower()))
