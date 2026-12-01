# Invoice & Receipt Data Extractor → Google Sheets

> Invoices in the inbox become clean, checked rows in a spreadsheet, with no manual typing.

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** 8

![Workflow in the n8n editor](canvas.png)

## The problem
Someone retypes vendor, invoice number, dates, tax and totals from PDF invoices into a sheet or accounting tool. It is slow and error-prone, and overdue bills get missed.

## What it does
- Watches Gmail for emails with PDF invoices/receipts and downloads the attachment
- Extracts the PDF text and lets Gemini pull out vendor, invoice number, dates, currency, subtotal, tax, total and category
- Checks the maths (subtotal + tax = total), missing fields and overdue dates
- Appends every invoice to a Google Sheet with a status column
- Alerts `#finance` on Slack when an invoice needs review

## Flow
```mermaid
flowchart LR
  n1(["Invoice Email (Gmail)"])
  n2["Read PDF Text"]
  n3["Extract Invoice Fields"]
  n4["Gemini"]
  n5["Check Maths & Flag"]
  n6["Log to Google Sheets"]
  n7{{"Needs Review?"}}
  n8["Alert Finance"]
  n1 --> n2
  n2 --> n3
  n4 -.-> n3
  n3 --> n5
  n5 --> n6
  n6 --> n7
  n7 -->|true| n8
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
   - Gmail (OAuth2)
   - Google Gemini API key
   - Google Sheets (OAuth2)
   - Slack
3. Create a Google Sheet with a tab named `Invoices` and the header row from *Log to Google Sheets*
4. Paste the sheet ID into *Log to Google Sheets*
5. Adjust the Gmail search query in the trigger to match your vendors
6. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** ~3-5 minutes per invoice; 5-8 hours a month at 100 invoices.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
