"""Helpers that keep candidate PII out of logs."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def file_ref(path: Path) -> str:
    """Stable, anonymous reference for a CV file (file names often contain the candidate's name)."""
    return "CV-" + hashlib.sha1(path.name.encode("utf-8")).hexdigest()[:6]


def mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    user, domain = email.split("@", 1)
    return f"{user[:1]}***@{domain}"


def initials(name: str) -> str:
    parts = [p for p in name.split() if p[:1].isalpha()]
    return " ".join(f"{p[0].upper()}." for p in parts) or "?"


def redact(text: str) -> str:
    """Mask emails and phone numbers in free text before it is logged."""
    text = EMAIL_RE.sub(lambda m: mask_email(m.group(0)), text)
    return PHONE_RE.sub("[phone]", text)
