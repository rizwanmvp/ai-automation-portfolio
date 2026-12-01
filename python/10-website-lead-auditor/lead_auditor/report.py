"""CSV lead sheet and Markdown summary."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from .auditor import Audit

CSV_COLUMNS = [
    "rank", "company", "url", "tier", "score", "platform", "https", "email_marketing", "chat", "reviews",
    "analytics", "meta_pixel", "meta_description", "html_kb", "script_count", "pagespeed_mobile",
    "gaps", "outreach_opener", "error",
]


def _row(rank: int, a: Audit) -> dict[str, object]:
    p = a.profile
    return {
        "rank": rank, "company": a.company, "url": a.url, "tier": a.tier, "score": a.score,
        "platform": p.platform, "https": "yes" if a.https else "no",
        "email_marketing": p.names("email_marketing"), "chat": p.names("chat"), "reviews": p.names("reviews"),
        "analytics": p.names("analytics"), "meta_pixel": "yes" if p.has("pixel") else "no",
        "meta_description": "yes" if p.meta_description else "no",
        "html_kb": p.html_kb if a.reachable else "", "script_count": p.script_count if a.reachable else "",
        "pagespeed_mobile": "" if a.pagespeed is None else a.pagespeed,
        "gaps": "; ".join(a.gaps), "outreach_opener": a.opener, "error": a.error,
    }


def write_csv(audits: list[Audit], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(_row(i, a) for i, a in enumerate(audits, start=1))
    return path


def render_markdown(audits: list[Audit]) -> str:
    tiers = Counter(a.tier for a in audits)
    lines = [
        "# Website lead audit",
        "",
        f"Audited **{len(audits)}** site(s): **{tiers['Hot']} Hot**, **{tiers['Warm']} Warm**, **{tiers['Cold']} Cold**.",
        "",
        "| # | Company | Tier | Score | Platform | Top gap |",
        "|---:|---|---|---:|---|---|",
    ]
    for i, a in enumerate(audits, start=1):
        top_gap = a.gaps[0] if a.gaps else "No obvious gaps"
        lines.append(f"| {i} | {a.company} | {a.tier} | {a.score:g} | {a.profile.platform or '-'} | {top_gap} |")
    hot_warm = [a for a in audits if a.tier in {"Hot", "Warm"}]
    if hot_warm:
        lines += ["", "## Priority leads", ""]
    for a in hot_warm:
        lines += [f"### {a.company} ({a.tier}, {a.score:g}/10)", "", f"- **Site:** {a.url}"]
        lines += [f"- **Gap:** {g}" for g in a.gaps]
        if a.opener:
            lines += ["", f"> {a.opener}"]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_markdown(audits: list[Audit], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(audits), encoding="utf-8")
    return path
