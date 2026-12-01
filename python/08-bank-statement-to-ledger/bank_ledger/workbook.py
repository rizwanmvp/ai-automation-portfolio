"""Excel output: Journal, Trial Balance, Review Queue and Reconciliation sheets."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from .classifier import Classification
from .journal import JournalLine, TrialBalanceRow, totals
from .statement import Reconciliation, Transaction

MONEY = "#,##0.00"
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)
ALERT_FONT = Font(bold=True, color="C00000")
OK_FONT = Font(bold=True, color="00703C")


def _sheet(wb: Workbook, title: str, headers: Sequence[str], widths: Sequence[int]) -> Worksheet:
    ws = wb.create_sheet(title)
    ws.append(list(headers))
    for col, width in enumerate(widths, start=1):
        ws.cell(row=1, column=col).fill = HEADER_FILL
        ws.cell(row=1, column=col).font = HEADER_FONT
        ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width
    ws.freeze_panes = "A2"
    return ws


def _append(ws: Worksheet, values: Iterable[Any]) -> None:
    ws.append(list(values))
    for cell in ws[ws.max_row]:
        if isinstance(cell.value, Decimal):
            cell.number_format = MONEY


def _journal_sheet(wb: Workbook, lines: list[JournalLine]) -> None:
    ws = _sheet(wb, "Journal", ["Voucher", "Date", "Account Head", "Dr (PKR)", "Cr (PKR)", "Narration"],
                [10, 12, 34, 16, 16, 48])
    for line in lines:
        _append(ws, [line.voucher, line.date, line.account, line.dr or None, line.cr or None, line.narration])
        ws.cell(row=ws.max_row, column=2).number_format = "yyyy-mm-dd"


def _trial_balance_sheet(wb: Workbook, rows: list[TrialBalanceRow]) -> None:
    ws = _sheet(wb, "Trial Balance", ["Account Head", "Dr (PKR)", "Cr (PKR)"], [34, 18, 18])
    for row in rows:
        _append(ws, [row.account, row.dr or None, row.cr or None])
    total_dr, total_cr = totals(rows)
    _append(ws, ["TOTAL", total_dr, total_cr])
    for cell in ws[ws.max_row]:
        cell.font = BOLD
    balanced = total_dr == total_cr
    ws.append(["Check (Dr = Cr)", "BALANCED" if balanced else f"OUT BY {total_dr - total_cr:,.2f}"])
    ws.cell(row=ws.max_row, column=2).font = OK_FONT if balanced else ALERT_FONT


def _review_sheet(wb: Workbook, txns: list[Transaction], cls: dict[int, Classification]) -> None:
    ws = _sheet(wb, "Review Queue",
                ["Row", "Date", "Description", "In/Out", "Amount (PKR)", "AI Suggestion", "Confidence", "Reason"],
                [6, 12, 40, 8, 16, 26, 11, 50])
    for txn in txns:
        c = cls[txn.row]
        if c.needs_review:
            _append(ws, [txn.row, txn.date, txn.description, "In" if txn.is_inflow else "Out", txn.amount,
                         c.suggested or "-", round(c.confidence, 2), c.reason])
            ws.cell(row=ws.max_row, column=2).number_format = "yyyy-mm-dd"


def _reconciliation_sheet(wb: Workbook, rec: Reconciliation) -> None:
    ws = _sheet(wb, "Reconciliation", ["Item", "Value"], [40, 50])
    _append(ws, ["Opening balance (PKR)", rec.opening_balance])
    _append(ws, ["Computed closing balance (PKR)", rec.computed_closing])
    _append(ws, ["Closing balance per statement (PKR)", rec.stated_closing])
    ws.append(["Status", "RECONCILED" if rec.ok else f"{len(rec.issues)} MISMATCH(ES) - REVIEW"])
    ws.cell(row=ws.max_row, column=2).font = OK_FONT if rec.ok else ALERT_FONT
    if rec.issues:
        ws.append([])
        ws.append(["Row / Description", "Expected | Stated | Difference (PKR)"])
        for issue in rec.issues:
            ws.append([f"Row {issue.row}: {issue.description}",
                       f"{issue.expected:,.2f} | {issue.stated:,.2f} | {issue.difference:,.2f}"])


def write_workbook(
    path: Path,
    lines: list[JournalLine],
    tb_rows: list[TrialBalanceRow],
    transactions: list[Transaction],
    classifications: dict[int, Classification],
    reconciliation: Reconciliation,
) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    _journal_sheet(wb, lines)
    _trial_balance_sheet(wb, tb_rows)
    _review_sheet(wb, transactions, classifications)
    _reconciliation_sheet(wb, reconciliation)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
