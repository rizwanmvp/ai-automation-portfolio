"""End-to-end pipeline: statement -> reconcile -> classify -> journal -> Excel + summary."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from .classifier import SUSPENSE, Classification, classify_all
from .gemini_client import JSONLLM
from .journal import JournalLine, TrialBalanceRow, build_journal, totals, trial_balance
from .rules import load_rules
from .statement import Reconciliation, Transaction, load_statement, reconcile
from .workbook import write_workbook

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChartOfAccounts:
    bank: str
    opening_equity: str
    accounts: list[str]

    @property
    def classifiable(self) -> list[str]:
        """Accounts the AI may choose from (never the bank itself)."""
        return [a for a in self.accounts if a not in (self.bank, self.opening_equity)]


@dataclass
class RunResult:
    transactions: list[Transaction]
    classifications: dict[int, Classification]
    journal: list[JournalLine]
    trial_balance: list[TrialBalanceRow]
    reconciliation: Reconciliation
    workbook_path: Path
    summary_path: Path

    @property
    def balanced(self) -> bool:
        dr, cr = totals(self.trial_balance)
        return dr == cr

    @property
    def review_count(self) -> int:
        return sum(c.needs_review for c in self.classifications.values())


def load_chart(path: Path) -> ChartOfAccounts:
    data = json.loads(path.read_text(encoding="utf-8"))
    names = [a["name"] for a in data["accounts"]]
    if SUSPENSE not in names:
        names.append(SUSPENSE)
    for required in (data["bank_account"], data["opening_equity_account"]):
        if required not in names:
            names.append(required)
    return ChartOfAccounts(data["bank_account"], data["opening_equity_account"], names)


def render_summary(result: RunResult, source: str) -> str:
    rec = result.reconciliation
    dr, cr = totals(result.trial_balance)
    counts = {s: sum(c.source == s for c in result.classifications.values()) for s in ("rule", "ai", "suspense")}
    lines = [
        f"# Ledger run summary - {source}",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Bank lines processed | {len(result.transactions)} |",
        f"| Classified by rules | {counts['rule']} |",
        f"| Classified by AI | {counts['ai']} |",
        f"| Sent to Review Queue (suspense) | {counts['suspense']} |",
        f"| Journal lines (2 per bank line + opening) | {len(result.journal)} |",
        f"| Trial balance Dr / Cr (PKR) | {dr:,.2f} / {cr:,.2f} |",
        f"| Trial balance check | {'BALANCED' if dr == cr else 'OUT OF BALANCE'} |",
        f"| Opening / closing balance (PKR) | {rec.opening_balance:,.2f} / {rec.computed_closing:,.2f} |",
        f"| Statement reconciliation | {'RECONCILED' if rec.ok else f'{len(rec.issues)} mismatch(es)'} |",
        "",
    ]
    if rec.issues:
        lines += ["## Balance mismatches", "", "| Row | Description | Expected | Stated | Difference |", "|---|---|---:|---:|---:|"]
        lines += [f"| {i.row} | {i.description} | {i.expected:,.2f} | {i.stated:,.2f} | {i.difference:,.2f} |"
                  for i in rec.issues]
        lines.append("")
    review = [t for t in result.transactions if result.classifications[t.row].needs_review]
    if review:
        lines += ["## Review queue", "", "| Row | Description | Amount (PKR) | AI suggestion | Reason |", "|---|---|---:|---|---|"]
        for t in review:
            c = result.classifications[t.row]
            lines.append(f"| {t.row} | {t.description} | {t.amount:,.2f} | {c.suggested or '-'} | {c.reason} |")
        lines.append("")
    lines += ["## Classification detail", "", "| Row | Description | In/Out | Amount (PKR) | Account head | Source | Confidence |",
              "|---|---|---|---:|---|---|---:|"]
    for t in result.transactions:
        c = result.classifications[t.row]
        lines.append(f"| {t.row} | {t.description} | {'In' if t.is_inflow else 'Out'} | {t.amount:,.2f} | "
                     f"{c.account} | {c.source} | {c.confidence:.2f} |")
    return "\n".join(lines) + "\n"


def run(
    statement_path: Path,
    chart_path: Path,
    rules_path: Path,
    out_dir: Path,
    llm: JSONLLM,
    threshold: float = 0.75,
    opening_balance: Decimal | None = None,
) -> RunResult:
    chart = load_chart(chart_path)
    rules = load_rules(rules_path, set(chart.accounts))
    transactions = load_statement(statement_path)
    log.info("Loaded %d transactions from %s", len(transactions), statement_path.name)

    rec = reconcile(transactions, opening_balance)
    for issue in rec.issues:
        log.warning("Balance mismatch on row %d: expected %s, statement shows %s", issue.row, issue.expected, issue.stated)

    classifications = classify_all(transactions, rules, chart.classifiable, llm, threshold)
    journal = build_journal(transactions, classifications, chart.bank, chart.opening_equity, rec.opening_balance)
    tb = trial_balance(journal)

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = statement_path.stem
    workbook_path = write_workbook(out_dir / f"ledger_{stem}.xlsx", journal, tb, transactions, classifications, rec)
    result = RunResult(transactions, classifications, journal, tb, rec, workbook_path, out_dir / f"ledger_{stem}_summary.md")
    result.summary_path.write_text(render_summary(result, statement_path.name), encoding="utf-8")
    return result
