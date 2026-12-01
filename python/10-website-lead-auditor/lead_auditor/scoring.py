"""Turn detected gaps into a 0-10 opportunity score and a Hot/Warm/Cold tier.

Higher score = more things a freelancer/agency could fix or add for this business.
"""

from __future__ import annotations

from dataclasses import dataclass

from .detect import TechProfile

HEAVY_HTML_KB = 300
HEAVY_SCRIPT_COUNT = 30
SLOW_PAGESPEED = 50
NON_STORE_FACTOR = 0.7  # brochure sites need fewer of these tools
HOT, WARM = 6.0, 3.5


@dataclass(frozen=True)
class Gap:
    key: str
    weight: float
    text: str


def find_gaps(profile: TechProfile, https: bool, pagespeed: int | None) -> list[Gap]:
    gaps: list[Gap] = []
    if not profile.has("email_marketing"):
        text = "No email marketing or abandoned-cart tool (e.g. Klaviyo, Mailchimp)" if profile.is_store \
            else "No email capture or newsletter tool (e.g. Mailchimp)"
        gaps.append(Gap("email", 2.0, text))
    if profile.is_store and not profile.has("reviews"):
        gaps.append(Gap("reviews", 1.5, "No product reviews app showing social proof"))
    if not profile.has("chat"):
        gaps.append(Gap("chat", 1.5, "No live chat or WhatsApp widget for pre-sale questions"))
    if not profile.has("analytics"):
        gaps.append(Gap("analytics", 1.0, "No Google Analytics / Tag Manager detected"))
    if not profile.has("pixel"):
        gaps.append(Gap("pixel", 1.0, "No Meta Pixel, so ad traffic cannot be retargeted"))
    if not profile.meta_description:
        gaps.append(Gap("meta", 1.0, "Missing meta description (weaker search snippets)"))
    if not https:
        gaps.append(Gap("ssl", 1.0, "No SSL: homepage served over plain HTTP"))
    if profile.html_kb > HEAVY_HTML_KB or profile.script_count > HEAVY_SCRIPT_COUNT:
        gaps.append(Gap("weight", 1.0, f"Heavy homepage ({profile.html_kb:g} KB HTML, {profile.script_count} scripts)"))
    if pagespeed is not None and pagespeed < SLOW_PAGESPEED:
        gaps.append(Gap("speed", 1.0, f"Slow on mobile (PageSpeed {pagespeed}/100)"))
    return sorted(gaps, key=lambda g: -g.weight)


def opportunity_score(gaps: list[Gap], is_store: bool) -> float:
    raw = sum(g.weight for g in gaps) * (1.0 if is_store else NON_STORE_FACTOR)
    return round(min(raw, 10.0), 1)


def tier(score: float) -> str:
    if score >= HOT:
        return "Hot"
    return "Warm" if score >= WARM else "Cold"
