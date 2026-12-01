"""Deterministic keyword rules: the cheap, auditable first pass before any AI."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .statement import Transaction

DIRECTIONS = {"in", "out", "any"}


@dataclass(frozen=True)
class Rule:
    account: str
    keywords: tuple[str, ...]
    direction: str = "any"

    def matches(self, txn: Transaction) -> str | None:
        """Return the matching keyword, or None."""
        if self.direction == "in" and not txn.is_inflow:
            return None
        if self.direction == "out" and txn.is_inflow:
            return None
        text = txn.description.upper()
        return next((kw for kw in self.keywords if kw.upper() in text), None)


def load_rules(path: Path, valid_accounts: set[str]) -> list[Rule]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rules: list[Rule] = []
    for i, item in enumerate(data.get("rules", []), start=1):
        account = item.get("account", "")
        direction = item.get("direction", "any")
        if account not in valid_accounts:
            raise ValueError(f"Rule {i}: account {account!r} is not in the chart of accounts")
        if direction not in DIRECTIONS:
            raise ValueError(f"Rule {i}: direction must be one of {sorted(DIRECTIONS)}")
        rules.append(Rule(account, tuple(item.get("keywords", [])), direction))
    return rules


def match_rule(txn: Transaction, rules: list[Rule]) -> tuple[Rule, str] | None:
    """First matching rule wins, so order rules from specific to general."""
    for rule in rules:
        keyword = rule.matches(txn)
        if keyword:
            return rule, keyword
    return None
