"""Command-line entry point: python -m lead_auditor --demo"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

import httpx

from .auditor import AuditContext, audit_all, load_leads
from .fake_llm import FakeLLM
from .fetch import FixtureFetcher, HttpFetcher
from .gemini_client import AsyncJSONLLM, client_from_env, load_env_file
from .report import write_csv, write_markdown

ROOT = Path(__file__).resolve().parent.parent
log = logging.getLogger("lead_auditor")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Audit store websites for marketing/tech gaps and draft outreach openers.")
    p.add_argument("--input", type=Path, default=ROOT / "samples" / "leads.csv", help="CSV with url (+ company) columns")
    p.add_argument("--out-dir", type=Path, default=ROOT / "output")
    p.add_argument("--concurrency", type=int, default=5, help="Sites audited in parallel")
    p.add_argument("--demo", action="store_true", help="Offline demo: saved HTML fixtures + fake AI, no network")
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args(argv)


def pick_llm(demo: bool) -> AsyncJSONLLM:
    client = None if demo else client_from_env()
    if client is None:
        if not demo:
            log.warning("GEMINI_API_KEY not set - using the offline template opener")
        return FakeLLM()
    log.info("Using Gemini model %s", client.model)
    return client


async def run(args: argparse.Namespace) -> int:
    leads = load_leads(args.input)
    llm = pick_llm(args.demo)
    if args.demo:
        fetcher, http = FixtureFetcher(ROOT / "samples" / "html"), None
        pagespeed_key = None
    else:
        fetcher, http = HttpFetcher(), httpx.AsyncClient()
        pagespeed_key = os.getenv("PAGESPEED_API_KEY", "").strip() or None
        if not pagespeed_key:
            log.info("PAGESPEED_API_KEY not set - skipping PageSpeed checks")
    log.info("Auditing %d site(s) with concurrency %d", len(leads), args.concurrency)
    try:
        audits = await audit_all(leads, AuditContext(fetcher, llm, http, pagespeed_key), args.concurrency)
    finally:
        await fetcher.aclose()
        if http:
            await http.aclose()
        if hasattr(llm, "aclose"):
            await llm.aclose()
    csv_path = write_csv(audits, args.out_dir / "lead_sheet.csv")
    md_path = write_markdown(audits, args.out_dir / "lead_summary.md")
    print(f"Lead sheet : {csv_path}")
    print(f"Summary    : {md_path}")
    print("Tiers      : " + ", ".join(f"{t} {sum(a.tier == t for a in audits)}" for t in ("Hot", "Warm", "Cold")))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    load_env_file(ROOT / ".env")
    if args.demo:
        args.input = ROOT / "samples" / "leads.csv"
    try:
        return asyncio.run(run(args))
    except (OSError, ValueError) as exc:
        log.error("%s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
