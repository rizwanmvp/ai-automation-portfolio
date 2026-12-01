"""Writes n8n/<slug>/README.md for every workflow. The Mermaid diagram is generated from the
workflow's real connections, so docs can never drift from the JSON. Run: python tools/build_docs.py"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "n8n"

DOCS = {
    "01-ai-email-triage": dict(
        pitch="Turns a messy inbox into a sorted one: every email labelled, leads and support drafted, the right people pinged.",
        problem="Owners and small teams lose 1-2 hours a day reading, sorting and answering routine email. Leads wait hours for a reply and go cold.",
        does=["Polls Gmail every minute for unread inbox mail",
              "Gemini classifies each email: sales lead, support, billing, promo or needs-human",
              "Applies the matching Gmail label",
              "Writes a reply for leads and support in the sender's language and saves it as a **draft** (a human still approves)",
              "Pings `#sales` for new leads and `#finance` for billing emails; marks promos as read"],
        creds=["Gmail (OAuth2)", "Google Gemini API key (free tier, aistudio.google.com)", "Slack"],
        setup=["Create Gmail labels (Leads, Support, Billing, Promo, Needs Human) and paste their IDs into the five *Label* nodes",
               "Pick your Slack channels in *Alert #sales* / *Alert #finance*",
               "Edit the tone and sign-off in the *Draft Reply* system message"],
        saved="~1 hour per person per day on a 60-100 email inbox"),
    "02-invoice-data-extractor": dict(
        pitch="Invoices in the inbox become clean, checked rows in a spreadsheet, with no manual typing.",
        problem="Someone retypes vendor, invoice number, dates, tax and totals from PDF invoices into a sheet or accounting tool. It is slow and error-prone, and overdue bills get missed.",
        does=["Watches Gmail for emails with PDF invoices/receipts and downloads the attachment",
              "Extracts the PDF text and lets Gemini pull out vendor, invoice number, dates, currency, subtotal, tax, total and category",
              "Checks the maths (subtotal + tax = total), missing fields and overdue dates",
              "Appends every invoice to a Google Sheet with a status column",
              "Alerts `#finance` on Slack when an invoice needs review"],
        creds=["Gmail (OAuth2)", "Google Gemini API key", "Google Sheets (OAuth2)", "Slack"],
        setup=["Create a Google Sheet with a tab named `Invoices` and the header row from *Log to Google Sheets*",
               "Paste the sheet ID into *Log to Google Sheets*",
               "Adjust the Gmail search query in the trigger to match your vendors"],
        saved="~3-5 minutes per invoice; 5-8 hours a month at 100 invoices"),
    "03-shopify-order-ops": dict(
        pitch="Every Shopify order logged, risk-checked by AI, and the owner notified, so risky cash-on-delivery orders get held before they ship.",
        problem="Stores (especially cash-on-delivery markets) lose money on fake or failed-delivery orders, and owners spend time scanning each order by hand.",
        does=["Triggers on every new Shopify order",
              "Reduces the huge Shopify payload to what ops needs",
              "Logs the order to a Google Sheet",
              "Gemini rates risk (COD + first order + high value, address mismatch, odd quantities) and explains why",
              "HIGH risk → Slack alert to hold the order; everything else → short Telegram note to the owner"],
        creds=["Shopify (Admin API access token)", "Google Gemini API key", "Google Sheets", "Slack", "Telegram bot"],
        setup=["Create a Shopify custom app with `read_orders` scope and add the token in n8n",
               "Create the `Orders` sheet tab and paste the sheet ID",
               "Set your Telegram chat ID in *Notify Owner*",
               "Tune the risk rules in the *AI Risk Check* system message for your market"],
        saved="Fewer failed COD deliveries plus ~30 minutes a day of manual order review"),
    "04-ai-lead-qualifier": dict(
        pitch="Website enquiries scored, logged and answered in seconds; sales only spends time on hot leads.",
        problem="Inbound leads sit in an inbox for hours. Sales wastes time on poor-fit enquiries, and good leads go to faster competitors.",
        does=["Hosted n8n form (or swap for a webhook from your site, Typeform, Webflow, etc.)",
              "Gemini scores the lead 0-100 on fit, budget, urgency and legitimacy and writes a summary and a personal reply",
              "Every lead is added to the CRM sheet",
              "Hot → Slack ping + instant reply with booking link; Warm → instant reply; Cold → CRM only"],
        creds=["Google Gemini API key", "Google Sheets", "Slack", "Gmail"],
        setup=["Create a `Leads` sheet tab and paste the sheet ID",
               "Edit the scoring criteria in *Score Lead* to match your offer",
               "Replace the booking link in *Reply to Lead*",
               "Optional: replace the form trigger with a Webhook node for your own website form"],
        saved="Reply time from hours to under a minute; ~5 hours a week of lead triage"),
    "05-meeting-notes-to-tasks": dict(
        pitch="Meeting transcripts become a summary, decisions, Notion tasks with owners, and a recap email automatically.",
        problem="After every meeting someone has to write notes, chase action items and email a recap. When nobody does it, tasks fall through the cracks.",
        does=["Watches a Google Drive folder for new transcripts (Zoom, Meet, Teams exports, Google Docs)",
              "Gemini extracts summary, decisions and action items (owner + due date), and only real tasks",
              "Creates one Notion task per action item",
              "Emails a formatted recap to attendees"],
        creds=["Google Drive (OAuth2)", "Google Gemini API key", "Notion", "Gmail"],
        setup=["Set the Drive folder ID in the trigger",
               "Create a Notion database with properties: Name (title), Owner (text), Status (select), Due (date); share it with your integration and paste its ID",
               "Set a fallback recipient in *Email Recap*"],
        saved="~20-30 minutes per meeting"),
    "06-linkedin-content-engine": dict(
        pitch="A daily, on-brand LinkedIn post drafted from fresh industry news, published only after you click Approve.",
        problem="Consistent posting builds pipeline, but finding a topic and writing a post every day takes 45+ minutes, so it gets skipped.",
        does=["Runs every weekday at 8am",
              "Reads an industry news RSS feed and keeps the 8 newest unique stories",
              "Gemini picks the most relevant story and writes a post plus alternative hooks",
              "Saves the draft to a content sheet",
              "Emails you Approve / Decline buttons (waits up to 8 hours)",
              "Approved posts are published to LinkedIn"],
        creds=["Google Gemini API key", "Google Sheets", "Gmail", "LinkedIn (OAuth2)"],
        setup=["Swap the RSS URL for your niche (Google News search RSS works for any topic)",
               "Edit the voice and audience in *Write Post*",
               "Set your email in *Ask for Approval* and your LinkedIn person ID in *Publish to LinkedIn*"],
        saved="~4 hours a week, with posts going out every weekday"),
    "07-ai-support-agent": dict(
        pitch="A 24/7 website chat agent that answers only from your FAQ and hands off to a human on Slack when it should.",
        problem="Customers ask the same 20 questions all day. Hiring for 24/7 cover is expensive, and generic chatbots make up answers.",
        does=["Hosted chat (embeddable on any site with n8n's chat widget)",
              "AI agent (Gemini) with 10-message conversation memory",
              "Looks up the FAQ / policy Google Sheet before every answer and refuses to invent policies or prices",
              "Escalates to `#support` on Slack with a summary when the customer is upset, asks for a person, or the FAQ has no answer"],
        creds=["Google Gemini API key", "Google Sheets", "Slack"],
        setup=["Create a `FAQ` sheet tab with columns `question`, `answer` and paste the sheet ID",
               "Replace `{{COMPANY}}` in the agent's system message",
               "Activate the workflow and embed the chat URL or widget on your site"],
        saved="Handles 60-80% of routine questions instantly, day and night"),
}

SAFE = re.compile(r"[^A-Za-z0-9]")


def mermaid(wf):
    ids = {n["name"]: "n%d" % i for i, n in enumerate(wf["nodes"])}
    lines = ["flowchart LR"]
    for n in wf["nodes"]:
        if n["type"].endswith("stickyNote"):
            continue
        label = n["name"].replace('"', "'")
        shape = ('(["%s"])' if "rigger" in n["type"] or n["type"].endswith(("formTrigger", "chatTrigger"))
                 else '{{"%s"}}' if n["type"].split(".")[-1] in ("if", "switch") else '["%s"]')
        lines.append(f"  {ids[n['name']]}{shape % label}")
    by_name = {n["name"]: n for n in wf["nodes"]}
    seen = set()
    for src, kinds in wf["connections"].items():
        names = branch_names(by_name[src])
        for kind, outs in kinds.items():
            for i, branch in enumerate(outs):
                for c in branch or []:
                    if kind != "main":
                        edge = f"  {ids[src]} -.-> {ids[c['node']]}"
                    elif names and i < len(names):
                        edge = f"  {ids[src]} -->|{names[i]}| {ids[c['node']]}"
                    else:
                        edge = f"  {ids[src]} --> {ids[c['node']]}"
                    if edge not in seen:
                        seen.add(edge)
                        lines.append(edge)
    return "\n".join(lines)


def branch_names(node):
    """Human labels for multi-output nodes (IF, Switch, Text Classifier)."""
    t, p = node["type"].split(".")[-1], node["parameters"]
    if t == "if":
        return ["true", "false"]
    if t == "switch":
        out = [r.get("outputKey", f"rule {i}") for i, r in enumerate(p.get("rules", {}).get("values", []))]
        return out + [p.get("options", {}).get("renameFallbackOutput", "fallback")]
    if t == "textClassifier":
        cats = [c["category"] for c in p["categories"]["categories"]]
        return cats + (["other"] if p.get("options", {}).get("fallback") == "other" else [])
    return None


def readme(slug, wf, d):
    nodes = [n for n in wf["nodes"] if not n["type"].endswith("stickyNote")]
    title = wf["name"].split("·", 1)[1].strip()
    return f"""# {title}

> {d['pitch']}

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** {len(nodes)}

![Workflow in the n8n editor](canvas.png)

## The problem
{d['problem']}

## What it does
{chr(10).join('- ' + x for x in d['does'])}

## Flow
```mermaid
{mermaid(wf)}
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
{chr(10).join('   - ' + c for c in d['creds'])}
{chr(10).join(f'{i + 3}. ' + s for i, s in enumerate(d['setup']))}
{len(d['setup']) + 3}. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** {d['saved']}.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
"""


if __name__ == "__main__":
    for slug, d in DOCS.items():
        wf = json.loads((ROOT / slug / "workflow.json").read_text(encoding="utf-8"))
        (ROOT / slug / "README.md").write_text(readme(slug, wf, d), encoding="utf-8")
        print("wrote", slug)
