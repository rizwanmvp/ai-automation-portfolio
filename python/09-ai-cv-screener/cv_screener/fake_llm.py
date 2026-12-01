"""Deterministic stand-in for Gemini so the demo and tests run offline with no API key.

It parses the same prompt the real model receives (job description + CV), does
keyword matching against the JD's must-have / nice-to-have bullets and applies the
same rubric the prompt describes. Good enough to show the pipeline; the real
model reads context (projects, seniority) that keywords cannot.
"""

from __future__ import annotations

import re
from typing import Any

from .screen import CV_MARKER, END_MARKER, JD_MARKER

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
YEARS_RE = re.compile(r"experience\s*:\s*(\d+(?:\.\d+)?)\+?\s*years?", re.IGNORECASE)
MIN_YEARS_RE = re.compile(r"(?:minimum|at least)\D{0,20}(\d+)\+?\s*years", re.IGNORECASE)


def split_prompt(prompt: str) -> tuple[str, str]:
    jd = prompt.split(JD_MARKER, 1)[1].split(CV_MARKER, 1)[0]
    cv = prompt.split(CV_MARKER, 1)[1].split(END_MARKER, 1)[0]
    return jd.strip(), cv.strip()


def jd_sections(jd: str) -> tuple[list[str], list[str]]:
    """Return (must_haves, nice_to_haves) bullet lists from the JD."""
    sections: dict[str, list[str]] = {"must": [], "nice": []}
    current: str | None = None
    for raw in jd.splitlines():
        line = raw.strip()
        if line.startswith(("- ", "* ")):
            if current:
                sections[current].append(line[2:].strip())
        elif line:
            lower = line.lower()
            current = "must" if "must" in lower else "nice" if "nice" in lower else None
    return sections["must"], sections["nice"]


def aliases(skill: str) -> list[str]:
    """'LLM APIs (OpenAI, Gemini)' -> ['LLM APIs', 'OpenAI', 'Gemini']"""
    head, _, rest = skill.partition("(")
    extra = [a.strip() for a in re.split(r",|/| or ", rest.rstrip(")")) if a.strip()]
    return [head.strip(), *extra]


def has_skill(cv: str, skill: str) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(a)}(?!\w)", cv, re.IGNORECASE) for a in aliases(skill))


class FakeLLM:
    """Implements the same ``generate_json`` contract as ``GeminiClient``."""

    def generate_json(self, prompt: str, schema: dict[str, Any] | None = None) -> dict[str, Any]:
        jd, cv = split_prompt(prompt)
        must, nice = jd_sections(jd)
        matched = [s for s in must if has_skill(cv, s)]
        missing = [s for s in must if s not in matched]
        nice_hit = [s for s in nice if has_skill(cv, s)]
        years = max((float(y) for y in YEARS_RE.findall(cv)), default=0.0)
        min_match = MIN_YEARS_RE.search(jd)
        min_years = float(min_match.group(1)) if min_match else 0.0

        score = (60 * len(matched) / max(len(must), 1)
                 + 20 * (min(years / min_years, 1.0) if min_years else 1.0)
                 + 10 * len(nice_hit) / max(len(nice), 1)
                 + (10 if matched else 0))
        if len(missing) >= 2:
            score = min(score, 50)

        red_flags = []
        if min_years and years < min_years:
            red_flags.append(f"Experience ({years:g} yrs) below the {min_years:g}-year minimum")
        if re.search(r"\bgap\b", cv, re.IGNORECASE):
            red_flags.append("Career gap mentioned; confirm reason in interview")

        email = EMAIL_RE.search(cv)
        name = next((ln.strip() for ln in cv.splitlines() if ln.strip()), "Unknown")
        return {
            "name": name.removeprefix("Name:").strip(),
            "email": email.group(0) if email else "",
            "years_experience": years,
            "must_have_skills_matched": matched,
            "missing_must_haves": missing,
            "nice_to_haves": nice_hit,
            "score": round(score),
            "rationale": self._rationale(matched, missing, must, years),
            "red_flags": red_flags,
        }

    @staticmethod
    def _rationale(matched: list[str], missing: list[str], must: list[str], years: float) -> str:
        first = f"Matches {len(matched)} of {len(must)} must-have skills with about {years:g} years of experience."
        second = f"Main gaps: {', '.join(missing)}." if missing else "Covers every core requirement in the brief."
        return f"{first} {second}"
