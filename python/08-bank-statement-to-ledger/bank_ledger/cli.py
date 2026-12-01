"""Command-line entry point: python -m bank_ledger --demo"""

from __future__ import annotations

import argparse
import logging
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .fake_llm import FakeLLM
from .gemini_client import JSONLLM, LLMError, client_from_env, load_env_file
from .pipeline import run
from .statement import StatementError

ROOT = Path(__file__).resolve().parent.parent
log = logging.getLogger("bank_ledger")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Convert a bank statement CSV into a double-entry ledger workbook.")
    p.add_argument("--statement", type=Path, default=ROOT / "samples" / "bank_statement.csv")
    p.add_argument("--chart", type=Path, default=ROOT / "config" / "chart_of_accounts.json")
    p.add_argument("--rules", type=Path, default=ROOT / "config" / "rules.yaml")
    p.add_argument("--out-dir", type=Path, default=ROOT / "output")
    p.add_argument("--threshold", type=float, default=0.75, help="Min AI confidence before suspense (0-1)")
    p.add_argument("--opening-balance", type=str, default=None, help="Override the derived opening balance")
    p.add_argument("--demo", action="store_true", help="Offline demo: bundled sample + deterministic fake AI")
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args(argv)


def pick_llm(demo: bool) -> JSONLLM:
    if demo:
        log.info("Demo mode: using deterministic offline classifier")
        return FakeLLM()
    client = client_from_env()
    if client is None:
        log.warning("GEMINI_API_KEY not set - falling back to the offline demo classifier")
        return FakeLLM()
    log.info("Using Gemini model %s", client.model)
    return client


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    load_env_file(ROOT / ".env")
    if args.demo:
        args.statement = ROOT / "samples" / "bank_statement.csv"
    try:
        opening = Decimal(args.opening_balance.replace(",", "")) if args.opening_balance else None
        result = run(args.statement, args.chart, args.rules, args.out_dir, pick_llm(args.demo), args.threshold, opening)
    except (StatementError, LLMError, ValueError, InvalidOperation, FileNotFoundError, KeyError) as exc:
        log.error("%s", exc)
        return 1
    print(f"Workbook : {result.workbook_path}")
    print(f"Summary  : {result.summary_path}")
    print(f"Trial balance: {'BALANCED' if result.balanced else 'OUT OF BALANCE'} | "
          f"review queue: {result.review_count} | balance mismatches: {len(result.reconciliation.issues)}")
    return 0 if result.balanced else 2


if __name__ == "__main__":
    sys.exit(main())
