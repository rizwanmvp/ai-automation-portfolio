# Website Lead Auditor

**Feed in a list of store URLs; get back a prioritised lead sheet showing what each site is missing, an opportunity score, and a personalised first line for your outreach email.**

## The problem

Agencies and freelancers selling e-commerce services (email flows, reviews, chat, tracking, speed) waste hours opening sites one by one, viewing source to see what tools they run, and then writing generic cold emails that get ignored. The good leads, the ones with obvious, fixable gaps, are buried in the same list as stores that already have everything.

## What it does

- **Fetches each homepage politely**: one GET per site, honest user agent, 15 s timeout, redirects followed, 5 MB cap, automatic `http://` fallback when HTTPS fails. Failures are recorded, never fatal.
- **Detects the stack from HTML signatures**: platform (Shopify, WooCommerce, BigCommerce, Wix, Squarespace), email marketing (Klaviyo, Mailchimp, Omnisend), chat (Tidio, Gorgias, Intercom, Zendesk, Tawk.to, WhatsApp button), reviews (Judge.me, Yotpo, Loox, Trustpilot, Stamped), analytics (GA4, GTM, Universal Analytics) and Meta Pixel.
- **Checks basics**: SSL, meta description, homepage HTML weight and script count, plus optional **Google PageSpeed Insights** mobile score (only if `PAGESPEED_API_KEY` is set; skipped gracefully otherwise).
- **Scores opportunity 0-10** from weighted gaps (missing email marketing counts most) and assigns **Hot / Warm / Cold**. Non-store sites are weighted down and not judged on store-only tools.
- **Writes a personalised opener with Gemini**: max 60 words (enforced in code), one concrete observation, acknowledges what they already do well, no hype words or emojis.
- **Runs concurrently** with `asyncio` + a semaphore (default 5 sites at once, AI calls capped at 2 for free-tier rate limits). Duplicate domains are removed.
- **Outputs** a CSV lead sheet (ready for Google Sheets / a CRM import) and a Markdown summary with priority leads.

## Architecture

```mermaid
flowchart LR
    L[leads.csv<br/>company, url] --> D[Dedupe domains]
    D --> S{{asyncio semaphore<br/>N sites in parallel}}
    S --> F[httpx fetch<br/>timeout, UA, http fallback]
    F --> T[Signature detection<br/>platform, email, chat, reviews,<br/>analytics, pixel, SEO, weight]
    F -. optional .-> P[PageSpeed Insights API]
    T --> G[Gap finder + weighted score<br/>Hot / Warm / Cold]
    P --> G
    G --> AI[Gemini 2.5 Flash<br/>60-word opener, JSON mode]
    AI --> O1[lead_sheet.csv]
    AI --> O2[lead_summary.md]
```

## Quick start

Requires [uv](https://docs.astral.sh/uv/) (Python 3.12 is fetched automatically).

```powershell
# 1. Offline demo: saved HTML of 6 fictional stores (+1 unreachable), fake AI, zero network
uv run --python 3.12 --with httpx python -m lead_auditor --demo

# 2. Real run on live sites with Gemini (and optional PageSpeed)
copy .env.example .env    # then set GEMINI_API_KEY (and PAGESPEED_API_KEY if you have one)
uv run --python 3.12 --with httpx python -m lead_auditor --input my_leads.csv --concurrency 8

# Tests (fully offline, HTTP mocked)
uv run --python 3.12 --with pytest --with httpx python -m pytest -q
```

Input CSV needs a `url` column; `company` is optional (the domain is used if missing). Outputs go to `output/lead_sheet.csv` and `output/lead_summary.md`.

| CLI flag | Default | Purpose |
|---|---|---|
| `--input` | `samples/leads.csv` | Lead list CSV |
| `--concurrency` | `5` | Sites audited in parallel |
| `--out-dir` | `output/` | Output folder |
| `--demo` | off | Offline demo with saved HTML fixtures |

## Configuration

| Env var | Required | Default | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | No (template opener without it) | - | Google AI Studio key (free tier works) |
| `GEMINI_MODEL` | No | `gemini-flash-latest` | Any Gemini model that supports JSON mode |
| `PAGESPEED_API_KEY` | No | - | Google PageSpeed Insights API key; speed check is skipped if empty |

## Sample output

From [`examples/lead_summary.md`](examples/lead_summary.md) (full sheet: [`examples/lead_sheet.csv`](examples/lead_sheet.csv)):

| # | Company | Tier | Score | Platform | Top gap |
|---:|---|---|---:|---|---|
| 1 | Thread & Loom | Hot | 7 | WooCommerce | No product reviews app showing social proof |
| 2 | Luna Roast Coffee | Hot | 6 | Shopify | No email marketing or abandoned-cart tool (e.g. Klaviyo, Mailchimp) |
| 3 | VelvetPaw Pets | Warm | 4.5 | Shopify | No product reviews app showing social proof |
| 4 | BrightNest Interiors | Cold | 3.1 | - | No email capture or newsletter tool (e.g. Mailchimp) |
| 5 | Copper Kettle Tea Co. | Cold | 1 | Shopify | Missing meta description (weaker search snippets) |
| 6 | PeakForm Supplements | Cold | 0 | Shopify | No obvious gaps |
| 7 | Salt & Sage Kitchen | Cold | 0 | - | Site unreachable - verify the URL |

```markdown
### Luna Roast Coffee (Hot, 6/10)

- **Gap:** No email marketing or abandoned-cart tool (e.g. Klaviyo, Mailchimp)
- **Gap:** No product reviews app showing social proof
- **Gap:** No live chat or WhatsApp widget for pre-sale questions
- **Gap:** No Meta Pixel, so ad traffic cannot be retargeted

> Hi Luna Roast Coffee team, I was looking at your Shopify store. One thing stood out: no email
> marketing or abandoned-cart tool (e.g. Klaviyo, Mailchimp). In my experience an abandoned-cart
> email flow usually recovers a few percent of lost checkouts. Would a short note on how I would
> set this up be useful?
```

Demo openers come from an offline template; with a key, Gemini writes each one from the same lead data.

## How to adapt it for your business

1. **Sell a different service?** Change the weights and wording in `lead_auditor/scoring.py` (e.g. an SEO agency would weight meta description and PageSpeed higher).
2. **Detect more tools**: add a line to `SIGNATURES` in `lead_auditor/detect.py` (a tool name and a few lowercase HTML substrings).
3. **Your voice**: edit the prompt in `lead_auditor/outreach.py` (tone, offer, call to action). The 60-word limit is enforced after generation.
4. **Feed a CRM**: import `lead_sheet.csv` into HubSpot, Pipedrive or Google Sheets, or call `audit_all()` from an n8n / Make.com webhook.
5. **Stay polite**: keep concurrency modest, audit only homepages, respect sites that block you, and follow anti-spam rules (CAN-SPAM / GDPR) when you send emails.

## Tech stack

Python 3.12, asyncio, httpx (async fetch + Gemini REST with retries/backoff), Google Gemini 2.5 Flash (JSON mode + response schema), Google PageSpeed Insights API (optional), argparse, pytest (offline fixtures, mocked HTTP).

## Time saved

Manually checking a store's stack and writing a tailored first line takes 5-8 minutes per site. For a list of 200 leads that is 17-25 hours; the auditor does the batch in a few minutes and you spend ~1 hour reviewing the Hot tier and editing openers. Roughly **15-20 hours saved per 200 leads**.

---

All stores in `samples/` and `examples/` are fictional and use the reserved `.example` domain; demo mode makes no network requests.
