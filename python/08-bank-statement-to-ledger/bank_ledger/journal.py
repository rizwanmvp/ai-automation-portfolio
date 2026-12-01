"""Turn classified bank lines into balanced double-entry journal lines and a trial balance."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .classifier import Classification
from .statement import Transaction

ZERO = Decimal("0.00")


@dataclass(frozen=True)
class JournalLine:
    voucher: str
    date: date
    account: str
    dr: Decimal
    cr: Decimal
    narration: str


@dataclass(frozen=True)
class TrialBalanceRow:
    account: str
    dr: Decimal
    cr: Decimal


def opening_entry(on: date, amount: Decimal, bank: str, equity: str) -> list[JournalLine]:
    if amount == ZERO:
        return []
    narration = "Opening bank balance b/f"
    dr_acc, cr_acc = (bank, equity) if amount > 0 else (equity, bank)
    value = abs(amount)
    return [
        JournalLine("JV-0000", on, dr_acc, value, ZERO, narration),
        JournalLine("JV-0000", on, cr_acc, ZERO, value, narration),
    ]


def entry_for(txn: Transaction, account: str, bank: str) -> list[JournalLine]:
    """Money in: Dr Bank / Cr account. Money out: Dr account / Cr Bank."""
    voucher = f"JV-{txn.row:04d}"
    dr_acc, cr_acc = (bank, account) if txn.is_inflow else (account, bank)
    return [
        JournalLine(voucher, txn.date, dr_acc, txn.amount, ZERO, txn.description),
        JournalLine(voucher, txn.date, cr_acc, ZERO, txn.amount, txn.description),
    ]


def build_journal(
    transactions: list[Transaction],
    classifications: dict[int, Classification],
    bank: str,
    equity: str,
    opening_balance: Decimal,
) -> list[JournalLine]:
    lines = opening_entry(transactions[0].date, opening_balance, bank, equity)
    for txn in transactions:
        lines.extend(entry_for(txn, classifications[txn.row].account, bank))
    return lines


def trial_balance(lines: list[JournalLine]) -> list[TrialBalanceRow]:
    net: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for line in lines:
        net[line.account] += line.dr - line.cr
    return [
        TrialBalanceRow(account, max(value, ZERO), max(-value, ZERO))
        for account, value in sorted(net.items())
        if value != ZERO
    ]


def totals(rows: list[TrialBalanceRow]) -> tuple[Decimal, Decimal]:
    return sum((r.dr for r in rows), ZERO), sum((r.cr for r in rows), ZERO)
