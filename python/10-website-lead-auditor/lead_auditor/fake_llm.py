"""Deterministic stand-in for Gemini so the demo and tests run offline with no API key."""

from __future__ import annotations

import json
from typing import Any

from .outreach import INPUT_MARKER

BENEFITS = {
    "email": "an abandoned-cart email flow usually recovers a few percent of lost checkouts",
    "capture": "a simple enquiry or newsletter signup turns one-off visitors into follow-up conversations",
    "reviews": "visible reviews on product pages tend to lift conversion for first-time buyers",
    "chat": "a chat or WhatsApp button catches buyers with a quick question before they leave",
    "analytics": "basic analytics would show which pages and channels actually sell",
    "pixel": "a Meta Pixel lets you retarget visitors who did not buy the first time",
    "meta": "a written meta description makes your search listing more clickable",
    "ssl": "moving to HTTPS removes the browser's 'Not secure' warning at checkout",
    "weight": "trimming unused scripts would make the homepage load faster on mobile",
}
KEYWORDS = {
    "email marketing": "email", "email capture": "capture","reviews": "reviews", "chat": "chat", "analytics": "analytics",
    "meta pixel": "pixel", "meta description": "meta", "ssl": "ssl", "heavy": "weight",
}


class FakeLLM:
    """Implements the same async ``generate_json`` contract as ``AsyncGeminiClient``."""

    def __init__(self) -> None:
        self.calls = 0

    async def generate_json(self, prompt: str, schema: dict[str, Any] | None = None) -> dict[str, str]:
        self.calls += 1
        lead = json.loads(prompt.split(INPUT_MARKER, 1)[1])
        gap = lead["top_gaps"][0]
        key = next((k for word, k in KEYWORDS.items() if word in gap.lower()), "analytics")
        site = f"{lead['platform']} store" if lead["platform"] != "unknown" else "website"
        praise = f"Nice work on the {lead['tools_in_use'][0]} setup. " if lead["tools_in_use"] else ""
        opener = (
            f"Hi {lead['company']} team, I was looking at your {site}. {praise}"
            f"One thing stood out: {gap[0].lower() + gap[1:]}. In my experience {BENEFITS[key]}. "
            "Would a short note on how I would set this up be useful?"
        )
        return {"opener": opener}
