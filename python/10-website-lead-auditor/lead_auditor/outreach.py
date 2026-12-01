"""Gemini-written, personalised cold-outreach opener (max 60 words, no hype)."""

from __future__ import annotations

import json
import logging
import re

from .gemini_client import AsyncJSONLLM, LLMError

MAX_WORDS = 60
INPUT_MARKER = "LEAD_JSON:"
SCHEMA = {"type": "OBJECT", "properties": {"opener": {"type": "STRING"}}, "required": ["opener"]}

log = logging.getLogger(__name__)


def build_prompt(company: str, platform: str, uses: list[str], gaps: list[str]) -> str:
    lead = {"company": company, "platform": platform or "unknown", "tools_in_use": uses, "top_gaps": gaps[:3]}
    return (
        "Write the opening lines of a cold email from a freelance e-commerce automation specialist.\n"
        f"Constraints: at most {MAX_WORDS} words; plain, friendly, specific; mention ONE concrete observation "
        "from top_gaps and the business benefit of fixing it; acknowledge something they already do well if "
        "tools_in_use is not empty; end with a low-pressure question. No hype words (revolutionary, skyrocket, "
        "game-changer), no emojis, no fake familiarity, no greeting line with a person's name.\n"
        'Return JSON: {"opener": "..."}\n'
        f"{INPUT_MARKER} {json.dumps(lead, ensure_ascii=False)}"
    )


def limit_words(text: str, max_words: int = MAX_WORDS) -> str:
    """Trim to max_words, preferring to cut at the last full sentence."""
    words = " ".join(text.split()).split(" ")
    if len(words) <= max_words:
        return " ".join(words)
    clipped = " ".join(words[:max_words])
    last_stop = max(clipped.rfind(". "), clipped.rfind("? "), clipped.rfind("! "))
    return clipped[: last_stop + 1] if last_stop > len(clipped) // 2 else re.sub(r"[,;:]$", "", clipped) + "..."


async def write_opener(llm: AsyncJSONLLM, company: str, platform: str, uses: list[str], gaps: list[str]) -> str:
    if not gaps:
        return ""
    try:
        data = await llm.generate_json(build_prompt(company, platform, uses, gaps), SCHEMA)
    except LLMError as exc:
        log.warning("%s: opener not generated (%s)", company, exc)
        return ""
    opener = str(data.get("opener", "")) if isinstance(data, dict) else ""
    return limit_words(opener.strip())
