from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from bank_ledger.cli import main
from bank_ledger.fake_llm import FakeLLM
from bank_ledger.journal import totals
from bank_ledger.pipeline import run

ROOT = Path(__file__).resolve().parent.parent


def run_demo(tmp_path: Path):
    return run(
        ROOT / "samples" / "bank_statement.csv",
        ROOT / "config" / "chart_of_accounts.json",
        ROOT / "config" / "rules.yaml",
        tmp_path,
        FakeLLM(),
    )


def test_every_voucher_is_balanced(tmp_path: Path) -> None:
    result = run_demo(tmp_path)
    vouchers: dict[str, Decimal] = {}
    for line in result.journal:
        vouchers[line.voucher] = vouchers.get(line.voucher, Decimal("0")) + line.dr - line.cr
    assert len(vouchers) == 27  # 26 bank lines + opening entry
    assert all(v == 0 for v in vouchers.values())


def test_trial_balance_balances_and_bank_matches_closing(tmp_path: Path) -> None:
    result = run_demo(tmp_path)
    dr, cr = totals(result.trial_balance)
    assert dr == cr
    bank = next(r for r in result.trial_balance if r.account == "Bank")
    assert bank.dr == Decimal("2030101.73")


def test_demo_routes_ambiguous_cash_to_review(tmp_path: Path) -> None:
    result = run_demo(tmp_path)
    review_rows = sorted(r for r, c in result.classifications.items() if c.needs_review)
    assert review_rows == [8, 16]


def test_workbook_has_expected_sheets(tmp_path: Path) -> None:
    result = run_demo(tmp_path)
    wb = load_workbook(result.workbook_path)
    assert wb.sheetnames == ["Journal", "Trial Balance", "Review Queue", "Reconciliation"]
    tb = wb["Trial Balance"]
    assert tb.cell(row=tb.max_row, column=2).value == "BALANCED"
    assert wb["Review Queue"].max_row == 3  # header + 2 items
    assert result.summary_path.read_text(encoding="utf-8").count("BALANCED") == 1


def test_cli_demo_exit_code(tmp_path: Path) -> None:
    assert main(["--demo", "--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "ledger_bank_statement.xlsx").is_file()
