"""Two-stage categorisation: keyword rules first, Gemini for whatever is left."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from .gemini_client import JSONLLM, LLMError
from .rules import Rule, match_rule
from .statement import Transaction

SUSPENSE = "Suspense – To Be Classified"
BATCH_SIZE = 40
INPUT_MARKER = "TRANSACTIONS_JSON:"

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Classification:
    account: str
    source: str  # "rule" | "ai" | "suspense"
    confidence: float
    reason: str
    suggested: str | None = None

    @property
    def needs_review(self) -> bool:
        return self.account == SUSPENSE


def response_schema(accounts: list[str]) -> dict[str, Any]:
    return {
        "type": "OBJECT",
        "properties": {
            "classifications": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "id": {"type": "INTEGER"},
                        "account": {"type": "STRING", "enum": accounts},
                        "confidence": {"type": "NUMBER"},
                        "reason": {"type": "STRING"},
                    },
                    "required": ["id", "account", "confidence", "reason"],
                },
            }
        },
        "required": ["classifications"],
    }


def build_prompt(pending: list[Transaction], accounts: list[str]) -> str:
    rows = [
        {
            "id": t.row,
            "date": t.date.isoformat(),
            "description": t.description,
            "direction": "money_in" if t.is_inflow else "money_out",
            "amount_pkr": str(t.amount),
        }
        for t in pending
    ]
    return (
        "You are a careful bookkeeper for a small Pakistani services company.\n"
        "Classify each bank transaction into exactly ONE account from the chart of accounts.\n"
        "Rules: money_in is usually income, loans or refunds; money_out is usually an expense, "
        "asset purchase, tax payment or drawing. Never invent accounts. "
        "confidence is 0.0-1.0; use below 0.6 when the description is ambiguous (e.g. cash withdrawals). "
        "reason is one short sentence.\n"
        f"CHART_OF_ACCOUNTS: {json.dumps(accounts, ensure_ascii=False)}\n"
        'Return JSON: {"classifications": [{"id", "account", "confidence", "reason"}]}\n'
        f"{INPUT_MARKER} {json.dumps(rows, ensure_ascii=False)}"
    )


def _suspense(reason: str, suggested: str | None = None, confidence: float = 0.0) -> Classification:
    return Classification(SUSPENSE, "suspense", confidence, reason, suggested)


def _from_ai_item(item: dict[str, Any], accounts: set[str], threshold: float) -> Classification:
    account = str(item.get("account", "")).strip()
    try:
        confidence = max(0.0, min(1.0, float(item.get("confidence", 0))))
    except (TypeError, ValueError):
        confidence = 0.0
    reason = str(item.get("reason", "")).strip() or "No reason given"
    if account not in accounts:
        return _suspense(f"AI suggested unknown account {account!r}", None, confidence)
    if confidence < threshold:
        return _suspense(f"Low confidence ({confidence:.2f}): {reason}", account, confidence)
    return Classification(account, "ai", confidence, reason)


def classify_with_llm(
    pending: list[Transaction], accounts: list[str], llm: JSONLLM, threshold: float
) -> dict[int, Classification]:
    results: dict[int, Classification] = {}
    for start in range(0, len(pending), BATCH_SIZE):
        batch = pending[start : start + BATCH_SIZE]
        try:
            data = llm.generate_json(build_prompt(batch, accounts), response_schema(accounts))
        except LLMError as exc:
            log.error("AI classification failed for %d rows: %s", len(batch), exc)
            results.update({t.row: _suspense(f"AI unavailable: {exc}") for t in batch})
            continue
        items = data.get("classifications", []) if isinstance(data, dict) else data
        by_id = {int(i["id"]): i for i in items if isinstance(i, dict) and str(i.get("id", "")).isdigit()}
        for txn in batch:
            item = by_id.get(txn.row)
            results[txn.row] = (
                _from_ai_item(item, set(accounts), threshold) if item else _suspense("AI returned no answer")
            )
    return results


def classify_all(
    transactions: list[Transaction],
    rules: list[Rule],
    accounts: list[str],
    llm: JSONLLM,
    threshold: float,
) -> dict[int, Classification]:
    results: dict[int, Classification] = {}
    pending: list[Transaction] = []
    for txn in transactions:
        hit = match_rule(txn, rules)
        if hit:
            rule, keyword = hit
            results[txn.row] = Classification(rule.account, "rule", 1.0, f"Rule keyword '{keyword}'")
        else:
            pending.append(txn)
    log.info("Rules classified %d rows; %d sent to AI", len(results), len(pending))
    if pending:
        results.update(classify_with_llm(pending, accounts, llm, threshold))
    return results
