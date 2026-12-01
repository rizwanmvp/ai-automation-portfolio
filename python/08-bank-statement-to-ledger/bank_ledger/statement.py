"""Load a bank statement CSV and reconcile its running balance."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED_COLUMNS = ("Date", "Description", "Debit", "Credit", "Balance")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y", "%d %b %Y")
CENT = Decimal("0.01")


class StatementError(ValueError):
    """Raised for malformed statement files."""


@dataclass(frozen=True)
class Transaction:
    row: int
    date: date
    description: str
    debit: Decimal  # money out of the bank account
    credit: Decimal  # money into the bank account
    balance: Decimal

    @property
    def is_inflow(self) -> bool:
        return self.credit > 0

    @property
    def amount(self) -> Decimal:
        return self.credit if self.is_inflow else self.debit


@dataclass(frozen=True)
class BalanceIssue:
    row: int
    date: date
    description: str
    expected: Decimal
    stated: Decimal

    @property
    def difference(self) -> Decimal:
        return self.stated - self.expected


@dataclass
class Reconciliation:
    opening_balance: Decimal
    computed_closing: Decimal
    stated_closing: Decimal
    issues: list[BalanceIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues and self.computed_closing == self.stated_closing


def parse_amount(raw: str | None) -> Decimal:
    """Parse '1,250.50', 'PKR 900', '(300)' or '' into a 2-dp Decimal."""
    text = (raw or "").strip().upper().replace("PKR", "").replace("RS.", "").replace(",", "").strip()
    if not text or text == "-":
        return Decimal("0.00")
    negative = text.startswith("(") and text.endswith(")")
    try:
        value = Decimal(text.strip("()"))
    except InvalidOperation as exc:
        raise StatementError(f"Not a valid amount: {raw!r}") from exc
    return (-value if negative else value).quantize(CENT)


def parse_date(raw: str) -> date:
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    raise StatementError(f"Unrecognised date: {raw!r}")


def _to_transaction(row_no: int, record: dict[str, str]) -> Transaction:
    debit, credit = parse_amount(record["Debit"]), parse_amount(record["Credit"])
    if debit < 0 or credit < 0:
        raise StatementError(f"Row {row_no}: negative Debit/Credit values are not supported")
    if (debit > 0) == (credit > 0):
        raise StatementError(f"Row {row_no}: exactly one of Debit or Credit must be filled")
    return Transaction(
        row=row_no,
        date=parse_date(record["Date"]),
        description=" ".join(record["Description"].split()),
        debit=debit,
        credit=credit,
        balance=parse_amount(record["Balance"]),
    )


def load_statement(path: Path) -> list[Transaction]:
    if not path.is_file():
        raise StatementError(f"Statement not found: {path}")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise StatementError(f"Missing column(s): {', '.join(missing)}")
        transactions = [_to_transaction(i, rec) for i, rec in enumerate(reader, start=1)]
    if not transactions:
        raise StatementError("Statement has no transactions")
    return transactions


def reconcile(transactions: list[Transaction], opening_balance: Decimal | None = None) -> Reconciliation:
    """Recompute the running balance from the opening balance and flag every row that disagrees.

    If no opening balance is given it is derived from the first row
    (balance + debit - credit).
    """
    first = transactions[0]
    opening = opening_balance if opening_balance is not None else first.balance + first.debit - first.credit
    running = opening
    issues: list[BalanceIssue] = []
    for txn in transactions:
        running += txn.credit - txn.debit
        if running != txn.balance:
            issues.append(BalanceIssue(txn.row, txn.date, txn.description, running, txn.balance))
    return Reconciliation(opening, running, transactions[-1].balance, issues)
