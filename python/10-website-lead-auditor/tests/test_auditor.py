import asyncio
import csv
from pathlib import Path

import httpx

from lead_auditor.auditor import AuditContext, audit_all, load_leads
from lead_auditor.cli import main
from lead_auditor.detect import detect
from lead_auditor.fake_llm import FakeLLM
from lead_auditor.fetch import FixtureFetcher, HttpFetcher
from lead_auditor.outreach import MAX_WORDS, limit_words
from lead_auditor.pagespeed import mobile_performance
from lead_auditor.scoring import find_gaps, opportunity_score, tier

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"


def demo_audits() -> dict:
    leads = load_leads(SAMPLES / "leads.csv")
    ctx = AuditContext(FixtureFetcher(SAMPLES / "html"), FakeLLM())
    return {a.company: a for a in asyncio.run(audit_all(leads, ctx, concurrency=3))}


def test_detects_full_stack() -> None:
    html = (SAMPLES / "html" / "peakform-supplements.example.html").read_text(encoding="utf-8")
    profile = detect(html, len(html))
    assert profile.platform == "Shopify"
    assert profile.tools["email_marketing"] == ["Klaviyo"]
    assert profile.tools["chat"] == ["Gorgias"]
    assert profile.tools["reviews"] == ["Judge.me"]
    assert "Google Tag Manager" in profile.tools["analytics"]
    assert profile.has("pixel") and profile.meta_description


def test_detects_woocommerce_and_missing_meta() -> None:
    html = (SAMPLES / "html" / "threadandloom.example.html").read_text(encoding="utf-8")
    profile = detect(html, len(html))
    assert profile.platform == "WooCommerce"
    assert profile.tools["email_marketing"] == ["Mailchimp"]
    assert profile.meta_description == ""


def test_scoring_and_tiers() -> None:
    bare = detect('<html><script src="https://cdn.shopify.com/t.js"></script></html>', 30)
    gaps = find_gaps(bare, https=False, pagespeed=35)
    assert {g.key for g in gaps} >= {"email", "ssl", "speed", "meta"}
    assert opportunity_score(gaps, is_store=True) == 10.0
    assert opportunity_score(gaps, is_store=False) < 10.0
    assert (tier(7.0), tier(4.0), tier(1.0)) == ("Hot", "Warm", "Cold")


def test_demo_end_to_end_tiers() -> None:
    audits = demo_audits()
    assert len(audits) == 7  # duplicate domain removed
    assert audits["Thread & Loom"].tier == "Hot" and not audits["Thread & Loom"].https
    assert audits["Luna Roast Coffee"].tier == "Hot"
    assert audits["VelvetPaw Pets"].tier == "Warm"
    assert not any("reviews" in g for g in audits["BrightNest Interiors"].gaps)  # not a store
    assert audits["PeakForm Supplements"].score == 0 and audits["PeakForm Supplements"].opener == ""
    assert not audits["Salt & Sage Kitchen"].reachable
    assert all(len(a.opener.split()) <= MAX_WORDS for a in audits.values())


def test_limit_words() -> None:
    text = "One two three. " * 30
    trimmed = limit_words(text, 20)
    assert len(trimmed.split()) <= 20 and trimmed.endswith(".")


def test_http_fetcher_falls_back_to_http() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.scheme == "https":
            raise httpx.ConnectError("ssl handshake failed")
        return httpx.Response(200, text="<html><title>ok</title></html>")

    async def go():
        fetcher = HttpFetcher(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
        page = await fetcher.fetch("legacy-shop.example")
        await fetcher.aclose()
        return page

    page = asyncio.run(go())
    assert page.ok and not page.https


def test_pagespeed_skips_without_key_and_parses_score() -> None:
    payload = {"lighthouseResult": {"categories": {"performance": {"score": 0.42}}}}

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=payload))) as c:
            return await mobile_performance(c, "https://x.example", None), await mobile_performance(c, "https://x.example", "k")

    assert asyncio.run(go()) == (None, 42)


def test_cli_demo_writes_outputs(tmp_path: Path) -> None:
    assert main(["--demo", "--out-dir", str(tmp_path)]) == 0
    with (tmp_path / "lead_sheet.csv").open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["tier"] == "Hot" and rows[-1]["tier"] == "Cold"
    assert "## Priority leads" in (tmp_path / "lead_summary.md").read_text(encoding="utf-8")
