# Bank Statement to Double-Entry Ledger (AI-assisted)

**Turn a raw bank statement CSV into a balanced journal, trial balance and review queue in seconds, with the AI only touching the lines your rules can't handle.**

## The problem

Small businesses and their accountants still post bank statements by hand: read each line, decide the account head, type a two-line journal entry, then chase the trial balance when it doesn't tie. A month with 200 bank lines easily costs half a day, and the mistakes (wrong head, missed line, transposed balance) surface only at year end.

## What it does

- **Reads any bank statement CSV** with `Date, Description, Debit, Credit, Balance` columns (handles `1,250.50`, `PKR 900`, `(300)` and common date formats).
- **Reconciles the running balance** line by line from the opening balance and flags every row where the bank's stated balance disagrees (typos, missing lines, bank errors).
- **Stage 1: keyword rules** (`config/rules.yaml`) classify the predictable lines (rent, payroll, tax payments, bank charges) at zero cost and with a full audit trail.
- **Stage 2: Google Gemini** classifies the remaining lines into **your** chart of accounts and returns a confidence score. Anything below the threshold (default 0.75) or outside the chart goes to **"Suspense – To Be Classified"** with the AI's suggestion, never silently guessed.
- **Posts double-entry**: every bank line becomes a balanced 2-line voucher against `Bank` (money in: Dr Bank / Cr head; money out: Dr head / Cr Bank), plus an opening-balance entry.
- **Builds an Excel workbook** with `Journal`, `Trial Balance` (with a Dr = Cr check), `Review Queue` and `Reconciliation` sheets, and a Markdown run summary.
- **All money is `Decimal`**, never float, so totals tie to the paisa.

## Architecture

```mermaid
flowchart LR
    A[Bank statement CSV] --> B[Parse and validate<br/>Decimal amounts]
    B --> C[Reconcile running balance]
    B --> D{Keyword rules<br/>rules.yaml}
    D -- matched --> F[Classified lines]
    D -- unmatched --> E[Gemini 2.5 Flash<br/>JSON schema + chart of accounts]
    E -- confidence >= threshold --> F
    E -- low confidence / unknown --> G[Suspense - To Be Classified]
    F --> H[Double-entry journal]
    G --> H
    H --> I[Trial balance Dr = Cr check]
    C --> J[Excel workbook + summary.md]
    I --> J
    G --> J
```

## Quick start

Requires [uv](https://docs.astral.sh/uv/) (Python 3.12 is fetched automatically).

```powershell
# 1. Offline demo: bundled fictional statement + deterministic fake AI, no API key needed
uv run --python 3.12 --with httpx --with openpyxl --with pyyaml python -m bank_ledger --demo

# 2. Real run with Gemini on your own statement
copy .env.example .env    # then put your GEMINI_API_KEY in .env
uv run --python 3.12 --with httpx --with openpyxl --with pyyaml python -m bank_ledger `
    --statement path\to\statement.csv --threshold 0.8

# Tests (fully offline)
uv run --python 3.12 --with pytest --with httpx --with openpyxl --with pyyaml python -m pytest -q
```

Output lands in `output/ledger_<statement>.xlsx` and `output/ledger_<statement>_summary.md`. If `GEMINI_API_KEY` is not set, the tool logs a warning and uses the offline classifier, so it never crashes on a missing key.

| CLI flag | Default | Purpose |
|---|---|---|
| `--statement` | `samples/bank_statement.csv` | Statement CSV to process |
| `--chart` | `config/chart_of_accounts.json` | Chart of accounts the AI must choose from |
| `--rules` | `config/rules.yaml` | Keyword rules (first match wins) |
| `--threshold` | `0.75` | Minimum AI confidence; below goes to suspense |
| `--opening-balance` | derived from row 1 | Override when row 1's balance is unreliable |
| `--out-dir` | `output/` | Where the workbook and summary are written |
| `--demo` | off | Offline demo with the bundled sample |

## Configuration

| Env var | Required | Default | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | No (demo without it) | - | Google AI Studio key (free tier works) |
| `GEMINI_MODEL` | No | `gemini-flash-latest` | Any Gemini model that supports JSON mode |

## Sample output

From [`examples/ledger_bank_statement_summary.md`](examples/ledger_bank_statement_summary.md) (the full workbook is [`examples/ledger_bank_statement.xlsx`](examples/ledger_bank_statement.xlsx)). The sample is a fictional services company with 26 bank lines and one deliberately mistyped balance:

| Metric | Value |
|---|---|
| Bank lines processed | 26 |
| Classified by rules | 16 |
| Classified by AI | 8 |
| Sent to Review Queue (suspense) | 2 |
| Journal lines (2 per bank line + opening) | 54 |
| Trial balance Dr / Cr (PKR) | 3,100,492.33 / 3,100,492.33 |
| Trial balance check | BALANCED |
| Opening / closing balance (PKR) | 1,250,000.00 / 2,030,101.73 |
| Statement reconciliation | 1 mismatch(es) |

| Row | Description | Expected | Stated | Difference |
|---|---|---:|---:|---:|
| 13 | POS SOCIALREACH ADS IE | 1,880,855.75 | 1,880,585.75 | -270.00 |

| Row | Description | Amount (PKR) | AI suggestion | Reason |
|---|---|---:|---|---|
| 8 | ATM CASH WDL GULBERG BR | 25,000.00 | Owner's Drawings | Low confidence (0.45): Cash withdrawal; purpose unknown |
| 16 | CHQ 004519 PAID - CASH | 50,000.00 | Owner's Drawings | Low confidence (0.38): Cheque encashed for cash; purpose unknown |

Journal sheet (first vouchers):

| Voucher | Date | Account Head | Dr (PKR) | Cr (PKR) | Narration |
|---|---|---|---:|---:|---|
| JV-0001 | 2026-10-01 | Bank | 450,000.00 | | IBFT IN FROM BLUEHAVEN TEXTILES INV-1041 |
| JV-0001 | 2026-10-01 | Service Revenue | | 450,000.00 | IBFT IN FROM BLUEHAVEN TEXTILES INV-1041 |
| JV-0002 | 2026-10-02 | Office Rent | 120,000.00 | | RENT OCT-26 SKYLINE ESTATES |
| JV-0002 | 2026-10-02 | Bank | | 120,000.00 | RENT OCT-26 SKYLINE ESTATES |

In demo mode the "AI" is a deterministic offline classifier; with a key, Gemini answers the same prompt.

## How to adapt it for your business

1. **Chart of accounts**: edit `config/chart_of_accounts.json` (or export it from QuickBooks, Xero, Zoho Books, ERPNext or Tally). The AI can only pick from this list.
2. **Rules**: add your recurring vendors and clients to `config/rules.yaml`. Every rule you add is one less AI call and one more line that is 100% predictable.
3. **Bank format**: if your bank exports different headers, rename them to `Date, Description, Debit, Credit, Balance` or adjust `REQUIRED_COLUMNS` in `bank_ledger/statement.py`.
4. **Threshold**: raise `--threshold` for audit-sensitive books, lower it for quick management accounts.
5. **Next step integrations**: push the journal to your accounting system's import template or API instead of Excel (the `JournalLine` dataclass is the single hand-off point).

## Tech stack

Python 3.12, httpx (Gemini REST, retries with backoff on 429/5xx), Google Gemini 2.5 Flash (JSON mode + response schema), openpyxl, PyYAML, `decimal.Decimal`, argparse, pytest (offline, mocked HTTP).

## Time saved

For a business with ~150-250 bank lines a month, manual posting and tie-out typically takes 3-5 hours. With rules covering the recurring lines and AI handling the rest, the work drops to reviewing the Review Queue and any balance mismatches: roughly **20-40 minutes a month**, or about **3-4 hours saved per month per bank account**.

---

All names, companies and amounts in `samples/` and `examples/` are fictional.
