"""Ranked CSV and Markdown shortlist outputs."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from .screen import CandidateResult

CSV_COLUMNS = [
    "rank", "name", "email", "score", "years_experience", "must_have_skills_matched",
    "missing_must_haves", "nice_to_haves", "red_flags", "rationale", "file", "error",
]


def _join(items: list[str]) -> str:
    return "; ".join(items)


def write_csv(results: list[CandidateResult], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:  # BOM so Excel opens it cleanly
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for rank, r in enumerate(results, start=1):
            writer.writerow({
                "rank": rank, "name": r.name, "email": r.email, "score": r.score,
                "years_experience": r.years_experience,
                "must_have_skills_matched": _join(r.must_have_skills_matched),
                "missing_must_haves": _join(r.missing_must_haves),
                "nice_to_haves": _join(r.nice_to_haves), "red_flags": _join(r.red_flags),
                "rationale": r.rationale, "file": r.file, "error": r.error or "",
            })
    return path


def _candidate_section(rank: int, r: CandidateResult) -> list[str]:
    return [
        f"### {rank}. {r.name} - {r.score}/100",
        "",
        f"- **Email:** {r.email or 'not found'}",
        f"- **Experience:** {r.years_experience:g} years",
        f"- **Must-haves matched:** {_join(r.must_have_skills_matched) or 'none'}",
        f"- **Missing must-haves:** {_join(r.missing_must_haves) or 'none'}",
        f"- **Nice-to-haves:** {_join(r.nice_to_haves) or 'none'}",
        f"- **Red flags:** {_join(r.red_flags) or 'none'}",
        f"- **Why:** {r.rationale}",
        f"- **Source file:** `{r.file}`",
        "",
    ]


def render_markdown(results: list[CandidateResult], role: str, top_n: int) -> str:
    lines = [
        f"# Shortlist: {role}",
        "",
        f"Screened **{len(results)}** CV(s) on {date.today().isoformat()}. Top {min(top_n, len(results))} below; "
        "full ranking in the CSV. AI scores are a first pass: a human makes the final call.",
        "",
        "| Rank | Candidate | Score | Years | Must-haves | Red flags |",
        "|---:|---|---:|---:|---|---|",
    ]
    for i, r in enumerate(results, start=1):
        total = len(r.must_have_skills_matched) + len(r.missing_must_haves)
        lines.append(f"| {i} | {r.name} | {r.score} | {r.years_experience:g} | "
                     f"{len(r.must_have_skills_matched)}/{total} | {len(r.red_flags)} |")
    lines += ["", f"## Top {min(top_n, len(results))} candidates", ""]
    for i, r in enumerate(results[:top_n], start=1):
        lines += _candidate_section(i, r)
    return "\n".join(lines)


def write_markdown(results: list[CandidateResult], role: str, top_n: int, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(results, role, top_n), encoding="utf-8")
    return path


def role_title(job_description: str) -> str:
    """First heading or first non-empty line of the JD."""
    for line in job_description.splitlines():
        if line.strip():
            return line.strip().lstrip("#").strip()
    return "Open role"
