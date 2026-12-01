# AI Automation Portfolio

**10 production-style AI automations for everyday business work: inbox, invoices, orders, leads, meetings, content, support, bookkeeping, hiring and prospecting.**

Built by **Rizwan Shoukat**, AI Automation Engineer @ [Zoraivo](https://zoraivo.com).
Each project solves a task that small businesses and e-commerce brands repeat every day, and includes setup steps and an estimate of the time it saves.

| | Stack |
|---|---|
| Workflow automation | n8n (7 workflows, validated against n8n 2.48) |
| Code automation | Python 3.12, httpx, asyncio, pytest (3 tools, fully tested) |
| AI | Google Gemini (free tier works); swappable for OpenAI / Claude / local models |
| Integrations | Gmail, Google Sheets, Google Drive, Slack, Shopify, Notion, Telegram, LinkedIn, PageSpeed Insights |

## The 10 automations

| # | Automation | What it replaces | Type |
|---|---|---|---|
| 01 | [AI Email Triage & Auto-Draft Replies](n8n/01-ai-email-triage) | Reading, sorting and answering routine email | n8n |
| 02 | [Invoice & Receipt Data Extractor](n8n/02-invoice-data-extractor) | Retyping PDF invoices into a sheet | n8n |
| 03 | [Shopify Order Ops: AI Risk Check](n8n/03-shopify-order-ops) | Manually reviewing orders, failed COD deliveries | n8n |
| 04 | [AI Lead Qualifier & Instant Follow-up](n8n/04-ai-lead-qualifier) | Slow, manual lead triage | n8n |
| 05 | [Meeting Transcript → Summary, Tasks & Recap](n8n/05-meeting-notes-to-tasks) | Writing notes and chasing action items | n8n |
| 06 | [Daily LinkedIn Content Engine (with approval)](n8n/06-linkedin-content-engine) | Finding topics and writing posts daily | n8n |
| 07 | [AI Customer Support Agent](n8n/07-ai-support-agent) | Answering the same questions 24/7 | n8n |
| 08 | [Bank Statement → Double-Entry Ledger](python/08-bank-statement-to-ledger) | Categorising bank lines and journal entries by hand | Python |
| 09 | [AI CV Screener](python/09-ai-cv-screener) | Reading 100 CVs for one job | Python |
| 10 | [Website Lead Auditor](python/10-website-lead-auditor) | Researching prospects' websites one by one | Python |

## Design principles
- **Human in the loop where it matters.** Replies are saved as drafts, posts need approval, and risky orders and unclear invoices go to a person.
- **No invented facts.** Prompts forbid made-up prices, dates and policies, and the support agent answers only from your FAQ.
- **Structured AI output.** Every AI step returns validated JSON (output parsers / response schemas), not free text.
- **Cheap to run.** Everything works on the Gemini free tier and self-hosted n8n.
- **No secrets in the repo.** Credentials are placeholders; Python tools read `.env` (see each `.env.example`).

## Try it
- **n8n workflows:** open a folder, then in n8n go to **Import from file** → `workflow.json`. Each folder's README lists the credentials and setup steps.
- **Python tools:** each one runs offline in demo mode with sample data, no API key needed:
  ```bash
  cd python/08-bank-statement-to-ledger
  uv run --python 3.12 --with httpx --with openpyxl --with pyyaml python -m bank_ledger --demo

  cd ../09-ai-cv-screener
  uv run --python 3.12 --with httpx --with pypdf --with python-docx python -m cv_screener --demo

  cd ../10-website-lead-auditor
  uv run --python 3.12 --with httpx python -m lead_auditor --demo
  ```
  With a free `GEMINI_API_KEY` in `.env`, drop `--demo` to run against real data.

## Quality checks
- `tools/validate_n8n.js` runs every workflow through n8n's own parameter validation: node versions, unknown or missing required parameters, and broken connections. All 7 workflows pass and import cleanly into n8n 2.48.6.
- Python tools ship with pytest suites that run offline, and have been run end-to-end against live Gemini (`gemini-flash-latest`).
- Each workflow folder includes a screenshot of the real n8n canvas (`canvas.png`).
- `tools/build_workflows.py` generates the workflow JSON from one source, so layout, credentials and the AI model are consistent across workflows.

## Work with me
Need something like this for your business? I build custom AI automations and agents on n8n, Make, Zapier or plain Python.
**Zoraivo**: [zoraivo.com](https://zoraivo.com)

## License
[MIT](LICENSE)
