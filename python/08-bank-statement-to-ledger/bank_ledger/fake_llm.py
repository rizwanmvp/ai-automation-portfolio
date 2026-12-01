"""Deterministic stand-in for Gemini so the demo and tests run offline with no API key.

It reads the same prompt the real model gets and answers with keyword heuristics,
which exercises the full parse/validate path of the pipeline.
"""

from __future__ import annotations

import json
from typing import Any

from .classifier import INPUT_MARKER

# keyword -> (account, confidence, reason)
HEURISTICS: list[tuple[str, str, float, str]] = [
    ("WORKSPACE", "Software Subscriptions", 0.93, "Productivity suite subscription"),
    ("CLOUDHOST", "Software Subscriptions", 0.84, "Cloud hosting charge"),
    ("LEGAL", "Professional Fees", 0.88, "Payment to a law firm"),
    ("ADS", "Advertising & Marketing", 0.95, "Online advertising spend"),
    ("STATIONER", "Office Supplies", 0.86, "Stationery purchase"),
    ("INWARD REMIT", "Service Revenue", 0.82, "Foreign client remittance, likely export services"),
    ("RIDE", "Travel & Conveyance", 0.90, "Ride-hailing fare"),
    ("DINER", "Meals & Entertainment", 0.80, "Restaurant bill"),
    ("ATM", "Owner's Drawings", 0.45, "Cash withdrawal; purpose unknown"),
    ("CASH", "Owner's Drawings", 0.38, "Cheque encashed for cash; purpose unknown"),
]


class FakeLLM:
    """Implements the same ``generate_json`` contract as ``GeminiClient``."""

    def __init__(self) -> None:
        self.calls = 0

    def generate_json(self, prompt: str, schema: dict[str, Any] | None = None) -> Any:
        self.calls += 1
        rows = json.loads(prompt.split(INPUT_MARKER, 1)[1])
        return {"classifications": [self._classify(r) for r in rows]}

    @staticmethod
    def _classify(row: dict[str, Any]) -> dict[str, Any]:
        text = row["description"].upper()
        for keyword, account, confidence, reason in HEURISTICS:
            if keyword in text:
                return {"id": row["id"], "account": account, "confidence": confidence, "reason": reason}
        return {"id": row["id"], "account": "Office Supplies", "confidence": 0.30, "reason": "No clear signal"}
