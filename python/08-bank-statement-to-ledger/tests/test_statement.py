from decimal import Decimal
from pathlib import Path

import pytest

from bank_ledger.statement import StatementError, load_statement, parse_amount, reconcile

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "bank_statement.csv"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1,250.50", "1250.50"), ("PKR 900", "900.00"), ("(300)", "-300.00"), ("", "0.00"), (" - ", "0.00")],
)
def test_parse_amount(raw: str, expected: str) -> None:
    assert parse_amount(raw) == Decimal(expected)


def test_parse_amount_rejects_garbage() -> None:
    with pytest.raises(StatementError):
        parse_amount("12abc")


def test_sample_loads_with_decimal_amounts() -> None:
    txns = load_statement(SAMPLE)
    assert len(txns) == 26
    assert all(isinstance(t.amount, Decimal) for t in txns)


def test_reconcile_flags_only_the_typo_row() -> None:
    rec = reconcile(load_statement(SAMPLE))
    assert rec.opening_balance == Decimal("1250000.00")
    assert [i.row for i in rec.issues] == [13]
    assert rec.issues[0].difference == Decimal("-270.00")
    assert rec.computed_closing == rec.stated_closing == Decimal("2030101.73")
    assert not rec.ok


def test_row_with_both_debit_and_credit_is_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("Date,Description,Debit,Credit,Balance\n2026-01-01,X,10,10,100\n", encoding="utf-8")
    with pytest.raises(StatementError, match="exactly one"):
        load_statement(bad)


def test_missing_column_is_reported(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("Date,Description,Debit,Credit\n", encoding="utf-8")
    with pytest.raises(StatementError, match="Balance"):
        load_statement(bad)
