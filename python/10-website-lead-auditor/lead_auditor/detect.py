"""Detect a site's tech stack and basic SEO hygiene from homepage HTML signatures."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# category -> tool -> lowercase substrings that identify it in the HTML
SIGNATURES: dict[str, dict[str, tuple[str, ...]]] = {
    "platform": {
        "Shopify": ("cdn.shopify.com", "shopify.theme", ".myshopify.com"),
        "WooCommerce": ("woocommerce", "wc-ajax", "wc-block"),
        "BigCommerce": ("cdn11.bigcommerce.com", "bigcommerce.com/s-"),
        "Wix": ("static.wixstatic.com", "wix-code"),
        "Squarespace": ("static1.squarespace.com",),
    },
    "email_marketing": {
        "Klaviyo": ("static.klaviyo.com", "klaviyo.js", "_learnq"),
        "Mailchimp": ("chimpstatic.com", "list-manage.com", "mailchimp"),
        "Omnisend": ("omnisnippet", "omnisend"),
    },
    "chat": {
        "Tidio": ("code.tidio.co",),
        "Gorgias": ("gorgias.chat", "gorgias-chat"),
        "Intercom": ("widget.intercom.io", "intercomsettings"),
        "Zendesk": ("static.zdassets.com", "zopim"),
        "Tawk.to": ("embed.tawk.to",),
        "WhatsApp button": ("wa.me/", "api.whatsapp.com/send"),
    },
    "reviews": {
        "Judge.me": ("judge.me", "jdgm-"),
        "Yotpo": ("yotpo.com", "yotpo-"),
        "Loox": ("loox.io",),
        "Trustpilot": ("widget.trustpilot.com",),
        "Stamped": ("stamped.io",),
    },
    "analytics": {
        "Google Analytics 4": ("googletagmanager.com/gtag/js",),
        "Google Tag Manager": ("googletagmanager.com/gtm.js", "gtm-"),
        "Universal Analytics": ("google-analytics.com/analytics.js",),
    },
    "pixel": {
        "Meta Pixel": ("connect.facebook.net", "fbevents.js", "fbq('init'", 'fbq("init"'),
    },
}

META_DESC_RE = re.compile(
    r"<meta\s+[^>]*(?:name=[\"']description[\"'][^>]*content=[\"']([^\"']*)[\"']"
    r"|content=[\"']([^\"']*)[\"'][^>]*name=[\"']description[\"'])",
    re.IGNORECASE,
)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
SCRIPT_RE = re.compile(r"<script\b", re.IGNORECASE)


@dataclass
class TechProfile:
    tools: dict[str, list[str]] = field(default_factory=dict)
    title: str = ""
    meta_description: str = ""
    script_count: int = 0
    html_kb: float = 0.0

    def has(self, category: str) -> bool:
        return bool(self.tools.get(category))

    def names(self, category: str) -> str:
        return ", ".join(self.tools.get(category, []))

    @property
    def platform(self) -> str:
        return self.names("platform")

    @property
    def is_store(self) -> bool:
        return self.has("platform") and self.platform not in {"Wix", "Squarespace"}


def detect_tools(html: str) -> dict[str, list[str]]:
    lower = html.lower()
    return {
        category: [tool for tool, needles in tools.items() if any(n in lower for n in needles)]
        for category, tools in SIGNATURES.items()
    }


def meta_description(html: str) -> str:
    match = META_DESC_RE.search(html)
    return " ".join((match.group(1) or match.group(2) or "").split()) if match else ""


def detect(html: str, size_bytes: int) -> TechProfile:
    title = TITLE_RE.search(html)
    return TechProfile(
        tools=detect_tools(html),
        title=" ".join(title.group(1).split()) if title else "",
        meta_description=meta_description(html),
        script_count=len(SCRIPT_RE.findall(html)),
        html_kb=round(size_bytes / 1024, 1),
    )
