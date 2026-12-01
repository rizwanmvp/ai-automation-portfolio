"""Generates the 7 n8n workflow JSON files in ../n8n/<NN-slug>/workflow.json.

Why a generator: one place for layout, credentials placeholders and the Gemini model node, so every
workflow is consistent and diffs stay readable. Run:  python tools/build_workflows.py
"""
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "n8n"
GEMINI_MODEL = "models/gemini-2.5-flash"
CRED = {
    "gemini": {"googlePalmApi": {"id": "REPLACE_ME", "name": "Google Gemini (free tier)"}},
    "gmail": {"gmailOAuth2": {"id": "REPLACE_ME", "name": "Gmail"}},
    "sheets": {"googleSheetsOAuth2Api": {"id": "REPLACE_ME", "name": "Google Sheets"}},
    "drive": {"googleDriveOAuth2Api": {"id": "REPLACE_ME", "name": "Google Drive"}},
    "slack": {"slackApi": {"id": "REPLACE_ME", "name": "Slack"}},
    "shopify": {"shopifyAccessTokenApi": {"id": "REPLACE_ME", "name": "Shopify"}},
    "telegram": {"telegramApi": {"id": "REPLACE_ME", "name": "Telegram bot"}},
    "notion": {"notionApi": {"id": "REPLACE_ME", "name": "Notion"}},
    "linkedin": {"linkedInOAuth2Api": {"id": "REPLACE_ME", "name": "LinkedIn"}},
}


def rl(value, mode="id", cached=None):
    """n8n resource-locator value."""
    out = {"__rl": True, "mode": mode, "value": value}
    if cached:
        out["cachedResultName"] = cached
    return out


SHEET_DOC = rl("REPLACE_WITH_GOOGLE_SHEET_ID", "id")


class WF:
    def __init__(self, name, tags):
        self.name, self.tags = name, tags
        self.nodes, self.conn = [], {}

    def node(self, name, type_, ver, x, y, params=None, cred=None, **extra):
        n = {"parameters": params or {}, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, self.name + name)),
             "name": name, "type": type_, "typeVersion": ver, "position": [x, y]}
        if cred:
            n["credentials"] = CRED[cred]
        n.update(extra)
        self.nodes.append(n)
        return name

    def note(self, text, x, y, w=420, h=260, color=None):
        p = {"content": text, "height": h, "width": w}
        if color:
            p["color"] = color
        self.node(f"Note {len(self.nodes)}", "n8n-nodes-base.stickyNote", 1, x, y, p)

    def link(self, src, dst, out=0, kind="main", inp=0):
        outs = self.conn.setdefault(src, {}).setdefault(kind, [])
        while len(outs) <= out:
            outs.append([])
        outs[out].append({"node": dst, "type": kind, "index": inp})

    def gemini(self, name, x, y, target, temperature=0.2):
        self.node(name, "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", 1, x, y,
                  {"modelName": GEMINI_MODEL, "options": {"temperature": temperature}}, "gemini")
        self.link(name, target, kind="ai_languageModel")

    def save(self, slug):
        d = ROOT / slug
        d.mkdir(parents=True, exist_ok=True)
        wf = {"name": self.name, "nodes": self.nodes, "connections": self.conn, "active": False,
              "settings": {"executionOrder": "v1"}, "pinData": {},
              "tags": [{"name": t} for t in self.tags], "meta": {"templateCredsSetupCompleted": False}}
        (d / "workflow.json").write_text(json.dumps(wf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", d / "workflow.json", f"({len(self.nodes)} nodes)")


def chain(w, name, x, y, prompt, system, parser=None):
    """Basic LLM Chain with a system message (and optional structured output parser)."""
    p = {"promptType": "define", "text": prompt,
         "messages": {"messageValues": [{"message": system}]}}
    if parser:
        p["hasOutputParser"] = True
    w.node(name, "@n8n/n8n-nodes-langchain.chainLlm", 1.7, x, y, p)
    return name


def parser(w, name, x, y, target, example):
    w.node(name, "@n8n/n8n-nodes-langchain.outputParserStructured", 1.3, x, y,
           {"schemaType": "fromJson", "jsonSchemaExample": json.dumps(example, indent=2), "autoFix": False})
    w.link(name, target, kind="ai_outputParser")


def slack_msg(w, name, x, y, channel, text):
    return w.node(name, "n8n-nodes-base.slack", 2.3, x, y,
                  {"select": "channel", "channelId": rl(channel, "name"), "text": text,
                   "otherOptions": {"includeLinkToWorkflow": False}}, "slack")


def sheet_append(w, name, x, y, sheet_name, columns):
    return w.node(name, "n8n-nodes-base.googleSheets", 4.7, x, y, {
        "operation": "append", "documentId": SHEET_DOC, "sheetName": rl(sheet_name, "name"),
        "columns": {"mappingMode": "defineBelow", "value": columns, "matchingColumns": [], "schema": [
            {"id": k, "displayName": k, "required": False, "defaultMatch": False, "display": True,
             "type": "string", "canBeUsedToMatch": True} for k in columns]},
        "options": {}}, "sheets")


# ---------------------------------------------------------------- 01 Email triage
def wf01():
    w = WF("01 · AI Email Triage & Auto-Draft Replies", ["portfolio", "gmail", "ai"])
    w.note("## AI Email Triage & Auto-Draft Replies\nEvery minute: read new unread emails, let Gemini classify them, "
           "label them, draft replies for leads & support (as **drafts**, a human still hits send), "
           "and ping the right Slack channel.\n\n**Setup:** connect Gmail, Gemini (free key), Slack. "
           "Replace the label IDs in the *Label* nodes with your own.", -40, -380, 520, 300, 4)
    t = w.node("New Email (Gmail)", "n8n-nodes-base.gmailTrigger", 1.3, 0, 0, {
        "pollTimes": {"item": [{"mode": "everyMinute"}]}, "simple": False,
        "filters": {"labelIds": ["INBOX"], "readStatus": "unread"}, "options": {}}, "gmail")
    c = w.node("Classify Email", "@n8n/n8n-nodes-langchain.textClassifier", 1.1, 240, 0, {
        "inputText": "=From: {{ $json.from.text }}\nSubject: {{ $json.subject }}\n\n{{ ($json.text || '').slice(0, 4000) }}",
        "categories": {"categories": [
            {"category": "sales_lead", "description": "Someone interested in buying, asking for a quote, pricing, demo or partnership."},
            {"category": "support", "description": "An existing customer with a question, problem, complaint or order issue."},
            {"category": "billing", "description": "Invoices, receipts, payment confirmations, payment reminders, refunds."},
            {"category": "spam_promo", "description": "Newsletters, marketing, cold sales pitches, automated notifications."},
            {"category": "other", "description": "Anything else that needs a human to look at it."}]},
        "options": {"fallback": "other",
                    "systemPromptTemplate": "You triage a small business inbox. Classify the email into exactly one category. Judge by intent, not keywords."}})
    w.link(t, c)
    w.gemini("Gemini", 240, 220, c, 0)
    labels = [("Label: Lead", "Label_LEADS"), ("Label: Support", "Label_SUPPORT"), ("Label: Billing", "Label_BILLING"),
              ("Label: Promo", "Label_PROMO"), ("Label: Needs Human", "Label_REVIEW")]
    for i, (n, lid) in enumerate(labels):
        w.node(n, "n8n-nodes-base.gmail", 2.1, 560, -260 + i * 160, {
            "operation": "addLabels", "messageId": "={{ $('New Email (Gmail)').item.json.id }}", "labelIds": [lid]}, "gmail")
        w.link(c, n, out=i)
    d = chain(w, "Draft Reply", 820, -180,
              "=Write a reply to this email.\n\nFrom: {{ $('New Email (Gmail)').item.json.from.text }}\n"
              "Subject: {{ $('New Email (Gmail)').item.json.subject }}\n\n{{ ($('New Email (Gmail)').item.json.text || '').slice(0, 4000) }}",
              "You are the friendly, concise assistant of a small business. Reply in the sender's language. "
              "Max 120 words. Answer what you can, ask at most 2 clarifying questions, never invent prices, "
              "dates or policies: write [CONFIRM: ...] where a human must fill something in. Plain text, no subject line, sign off as 'The Team'.")
    w.link("Label: Lead", d)
    w.link("Label: Support", d)
    w.gemini("Gemini (writer)", 820, 40, d, 0.5)
    dr = w.node("Save as Gmail Draft", "n8n-nodes-base.gmail", 2.1, 1120, -180, {
        "resource": "draft", "subject": "=Re: {{ $('New Email (Gmail)').item.json.subject }}", "emailType": "text",
        "message": "={{ $json.text }}",
        "options": {"threadId": "={{ $('New Email (Gmail)').item.json.threadId }}",
                    "sendTo": "={{ $('New Email (Gmail)').item.json.from.value[0].address }}"}}, "gmail")
    w.link(d, dr)
    s1 = slack_msg(w, "Alert #sales", 820, -380, "#sales",
                   "=:incoming_envelope: *New lead email* from {{ $('New Email (Gmail)').item.json.from.text }}\n"
                   "*Subject:* {{ $('New Email (Gmail)').item.json.subject }}\nA reply draft is waiting in Gmail.")
    w.link("Label: Lead", s1)
    s2 = slack_msg(w, "Alert #finance", 820, 220, "#finance",
                   "=:receipt: *Billing email* from {{ $('New Email (Gmail)').item.json.from.text }}: "
                   "{{ $('New Email (Gmail)').item.json.subject }}")
    w.link("Label: Billing", s2)
    m = w.node("Mark Promo as Read", "n8n-nodes-base.gmail", 2.1, 820, 400, {
        "operation": "markAsRead", "messageId": "={{ $('New Email (Gmail)').item.json.id }}"}, "gmail")
    w.link("Label: Promo", m)
    w.save("01-ai-email-triage")


# ---------------------------------------------------------------- 02 Invoice extractor
def wf02():
    w = WF("02 · Invoice & Receipt Data Extractor → Google Sheets", ["portfolio", "finance", "ai", "ocr"])
    w.note("## Invoice & Receipt Extractor\nInvoices arrive by email as PDFs. Gemini reads them, pulls out vendor, "
           "number, dates, tax and total, checks the maths, logs everything to Google Sheets and alerts finance "
           "when something needs review.\n\n**Setup:** Gmail, Gemini, Google Sheets (sheet `Invoices`), Slack.",
           -40, -360, 520, 280, 4)
    t = w.node("Invoice Email (Gmail)", "n8n-nodes-base.gmailTrigger", 1.3, 0, 0, {
        "pollTimes": {"item": [{"mode": "everyHour"}]}, "simple": False,
        "filters": {"q": "has:attachment filename:pdf (invoice OR receipt OR bill)"},
        "options": {"downloadAttachments": True}}, "gmail")
    e = w.node("Read PDF Text", "n8n-nodes-base.extractFromFile", 1.1, 240, 0, {
        "operation": "pdf", "binaryPropertyName": "attachment_0", "options": {}})
    w.link(t, e)
    x = w.node("Extract Invoice Fields", "@n8n/n8n-nodes-langchain.informationExtractor", 1.2, 480, 0, {
        "text": "={{ ($json.text || '').slice(0, 12000) }}",
        "schemaType": "fromJson",
        "jsonSchemaExample": json.dumps({
            "vendor_name": "Acme Supplies Ltd", "invoice_number": "INV-1042", "invoice_date": "2026-11-28",
            "due_date": "2026-12-28", "currency": "USD", "subtotal": 1000.0, "tax_amount": 170.0,
            "total_amount": 1170.0, "category": "Office supplies", "line_items_summary": "10x paper boxes, 2x toner"},
            indent=2),
        "options": {"systemPromptTemplate": "You extract accounting data from invoices and receipts. Use ISO dates (YYYY-MM-DD). "
                    "Numbers without currency symbols or thousands separators. If a field is not on the document return null; never guess."}})
    w.link(e, x)
    w.gemini("Gemini", 480, 220, x, 0)
    v = w.node("Check Maths & Flag", "n8n-nodes-base.code", 2, 760, 0, {"jsCode": """// Validate each extracted invoice before it reaches the books.
return $input.all().map(item => {
  const o = item.json.output || {};
  const issues = [];
  const sub = Number(o.subtotal) || 0, tax = Number(o.tax_amount) || 0, total = Number(o.total_amount) || 0;
  if (!o.vendor_name) issues.push('vendor missing');
  if (!o.invoice_number) issues.push('invoice number missing');
  if (!total) issues.push('total missing');
  if (sub && total && Math.abs(sub + tax - total) > 0.01) issues.push(`subtotal + tax (${(sub + tax).toFixed(2)}) != total (${total.toFixed(2)})`);
  if (o.due_date && new Date(o.due_date) < new Date()) issues.push('already overdue');
  return { json: { ...o, status: issues.length ? 'NEEDS REVIEW' : 'OK', issues: issues.join('; '),
                   source_email: $('Invoice Email (Gmail)').item.json.subject, logged_at: new Date().toISOString() } };
});"""})
    w.link(x, v)
    cols = ["logged_at", "vendor_name", "invoice_number", "invoice_date", "due_date", "currency", "subtotal",
            "tax_amount", "total_amount", "category", "status", "issues", "source_email"]
    s = sheet_append(w, "Log to Google Sheets", 1000, 0, "Invoices", {k: "={{ $json.%s }}" % k for k in cols})
    w.link(v, s)
    f = w.node("Needs Review?", "n8n-nodes-base.if", 2.2, 1240, 0, {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                       "conditions": [{"id": "c1", "leftValue": "={{ $('Check Maths & Flag').item.json.status }}",
                                       "rightValue": "NEEDS REVIEW", "operator": {"type": "string", "operation": "equals"}}],
                       "combinator": "and"}, "options": {}})
    w.link(s, f)
    a = slack_msg(w, "Alert Finance", 1480, -100, "#finance",
                  "=:warning: *Invoice needs review*: {{ $('Check Maths & Flag').item.json.vendor_name }} "
                  "#{{ $('Check Maths & Flag').item.json.invoice_number }} ({{ $('Check Maths & Flag').item.json.currency }} "
                  "{{ $('Check Maths & Flag').item.json.total_amount }})\nIssues: {{ $('Check Maths & Flag').item.json.issues }}")
    w.link(f, a, out=0)
    w.save("02-invoice-data-extractor")


# ---------------------------------------------------------------- 03 Shopify order ops
def wf03():
    w = WF("03 · Shopify Order Ops: AI Risk Check & Owner Alerts", ["portfolio", "shopify", "ecommerce", "ai"])
    w.note("## Shopify Order Ops\nEvery new order is logged to Google Sheets, then Gemini checks it for risk "
           "(COD fraud signals, mismatched addresses, unusual quantities). Risky orders go to Slack to be held; "
           "normal orders send a short Telegram note to the store owner.\n\n**Setup:** Shopify, Gemini, Sheets (`Orders`), Slack, Telegram.",
           -40, -380, 540, 300, 4)
    t = w.node("New Shopify Order", "n8n-nodes-base.shopifyTrigger", 1, 0, 0, {"topic": "orders/create"}, "shopify")
    s = w.node("Shape Order", "n8n-nodes-base.code", 2, 240, 0, {"jsCode": """// Keep only what ops needs; Shopify payloads are huge.
return $input.all().map(({ json: o }) => {
  const ship = o.shipping_address || {};
  const bill = o.billing_address || {};
  return { json: {
    order: o.name, created_at: o.created_at, total: Number(o.total_price), currency: o.currency,
    gateway: (o.payment_gateway_names || []).join(', ') || 'unknown',
    customer: [o.customer?.first_name, o.customer?.last_name].filter(Boolean).join(' '),
    email: o.email, phone: ship.phone || o.phone || '',
    items: (o.line_items || []).map(li => `${li.quantity}x ${li.title}`).join(', '),
    item_count: (o.line_items || []).reduce((n, li) => n + li.quantity, 0),
    ship_to: [ship.address1, ship.city, ship.country].filter(Boolean).join(', '),
    bill_to: [bill.address1, bill.city, bill.country].filter(Boolean).join(', '),
    customer_orders: o.customer?.orders_count ?? 0, note: o.note || '',
  } };
});"""})
    w.link(t, s)
    cols = ["order", "created_at", "customer", "email", "phone", "items", "total", "currency", "gateway", "ship_to"]
    log = sheet_append(w, "Log Order", 480, 0, "Orders", {k: "={{ $json.%s }}" % k for k in cols})
    w.link(s, log)
    r = chain(w, "AI Risk Check", 720, 0,
              "=Order: {{ JSON.stringify($('Shape Order').item.json) }}",
              "You review e-commerce orders for an online store. Assess fraud / failed-delivery risk. Signals: cash on delivery "
              "with first-time customer and high value, shipping and billing in different countries, incomplete address or phone, "
              "unusually high quantity of one item, suspicious notes. Be calibrated: most orders are LOW.", parser=True)
    w.link(log, r)
    w.gemini("Gemini", 640, 220, r, 0)
    parser(w, "Risk JSON", 820, 220, r, {"risk_level": "LOW", "reasons": ["first order", "complete address"],
                                         "recommended_action": "fulfil", "owner_summary": "Rs 4,500 COD order, 2 items, looks normal."})
    f = w.node("High Risk?", "n8n-nodes-base.if", 2.2, 1040, 0, {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                       "conditions": [{"id": "c1", "leftValue": "={{ $json.output.risk_level }}", "rightValue": "HIGH",
                                       "operator": {"type": "string", "operation": "equals"}}], "combinator": "and"},
        "options": {}})
    w.link(r, f)
    a = slack_msg(w, "Hold Order (Slack)", 1280, -120, "#orders",
                  "=:rotating_light: *Hold order {{ $('Shape Order').item.json.order }}* ({{ $('Shape Order').item.json.currency }} "
                  "{{ $('Shape Order').item.json.total }}, {{ $('Shape Order').item.json.gateway }})\n"
                  "Why: {{ $json.output.reasons.join(', ') }}\nSuggested: {{ $json.output.recommended_action }}")
    w.link(f, a, out=0)
    tg = w.node("Notify Owner (Telegram)", "n8n-nodes-base.telegram", 1.2, 1280, 120, {
        "chatId": "REPLACE_WITH_TELEGRAM_CHAT_ID",
        "text": "=New order {{ $('Shape Order').item.json.order }}: {{ $json.output.owner_summary }}",
        "additionalFields": {"appendAttribution": False}}, "telegram")
    w.link(f, tg, out=1)
    w.save("03-shopify-order-ops")


# ---------------------------------------------------------------- 04 Lead qualifier
def wf04():
    w = WF("04 · AI Lead Qualifier & Instant Follow-up", ["portfolio", "sales", "crm", "ai"])
    w.note("## AI Lead Qualifier\nA website enquiry form feeds Gemini, which scores the lead 0-100, tags it Hot / Warm / Cold, "
           "writes a one-line summary and a personal reply. Every lead lands in the CRM sheet; Hot leads ping sales on "
           "Slack and get a reply with a booking link within seconds.\n\n**Setup:** Gemini, Sheets (`Leads`), Slack, Gmail. "
           "Change the booking link in *Reply to Lead*.", -40, -400, 560, 300, 4)
    t = w.node("Enquiry Form", "n8n-nodes-base.formTrigger", 2.3, 0, 0, {
        "formTitle": "Tell us about your project",
        "formDescription": "We reply within one business day.",
        "formFields": {"values": [
            {"fieldLabel": "Name", "requiredField": True},
            {"fieldLabel": "Email", "fieldType": "email", "requiredField": True},
            {"fieldLabel": "Company"},
            {"fieldLabel": "Website"},
            {"fieldLabel": "Budget", "fieldType": "dropdown", "fieldOptions": {"values": [
                {"option": "Under $500"}, {"option": "$500 - $2,000"}, {"option": "$2,000 - $10,000"}, {"option": "$10,000+"}]}},
            {"fieldLabel": "What do you need?", "fieldType": "textarea", "requiredField": True}]},
        "options": {"respondWithOptions": {"values": {"formSubmittedText": "Thanks! We'll be in touch shortly."}}}},
        webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "wf04-form")))
    q = chain(w, "Score Lead", 260, 0, "=Lead: {{ JSON.stringify($json) }}",
              "You qualify inbound B2B leads for an AI automation agency. Score 0-100 on: clear problem we can solve "
              "(automation, AI agents, integrations), budget fit (>= $500 is fit), urgency, company legitimacy (real website/company), "
              "decision-maker signals. Tier: Hot >= 70, Warm 40-69, Cold < 40. reply: warm, specific to their message, max 90 words, "
              "no prices, end with an invitation to book a call.", parser=True)
    w.link(t, q)
    w.gemini("Gemini", 180, 220, q, 0.3)
    parser(w, "Lead JSON", 360, 220, q, {"score": 82, "tier": "Hot", "summary": "Shopify brand wants abandoned-cart + support automation, budget $2k-10k.",
                                         "service_fit": "E-commerce automation", "reply": "Hi Sara, ..."})
    cols = {"submitted_at": "={{ $now.toISO() }}", "name": "={{ $('Enquiry Form').item.json.Name }}",
            "email": "={{ $('Enquiry Form').item.json.Email }}", "company": "={{ $('Enquiry Form').item.json.Company }}",
            "budget": "={{ $('Enquiry Form').item.json.Budget }}", "score": "={{ $json.output.score }}",
            "tier": "={{ $json.output.tier }}", "summary": "={{ $json.output.summary }}", "status": "New"}
    crm = sheet_append(w, "Add to CRM Sheet", 560, 0, "Leads", cols)
    w.link(q, crm)
    sw = w.node("Route by Tier", "n8n-nodes-base.switch", 3.2, 800, 0, {
        "rules": {"values": [
            {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                            "conditions": [{"leftValue": "={{ $('Score Lead').item.json.output.tier }}", "rightValue": tier,
                                            "operator": {"type": "string", "operation": "equals"}}], "combinator": "and"},
             "renameOutput": True, "outputKey": tier} for tier in ("Hot", "Warm")]},
        "options": {"fallbackOutput": "extra", "renameFallbackOutput": "Cold"}})
    w.link(crm, sw)
    s = slack_msg(w, "Ping Sales", 1060, -160, "#sales",
                  "=:fire: *Hot lead ({{ $('Score Lead').item.json.output.score }}/100)*: {{ $('Enquiry Form').item.json.Name }} "
                  "({{ $('Enquiry Form').item.json.Company }}, {{ $('Enquiry Form').item.json.Budget }})\n{{ $('Score Lead').item.json.output.summary }}")
    w.link(sw, s, out=0)
    g = w.node("Reply to Lead", "n8n-nodes-base.gmail", 2.1, 1060, 40, {
        "sendTo": "={{ $('Enquiry Form').item.json.Email }}", "subject": "=Re: your project enquiry",
        "emailType": "text",
        "message": "={{ $('Score Lead').item.json.output.reply }}\n\nBook a 20-minute call: https://cal.com/REPLACE-ME\n\nBest regards",
        "options": {"appendAttribution": False}}, "gmail")
    w.link(sw, g, out=0)
    w.link(sw, g, out=1)
    n = w.node("Cold: CRM only", "n8n-nodes-base.noOp", 1, 1060, 220)
    w.link(sw, n, out=2)
    w.save("04-ai-lead-qualifier")


# ---------------------------------------------------------------- 05 Meeting notes
def wf05():
    w = WF("05 · Meeting Transcript → Summary, Tasks & Recap Email", ["portfolio", "productivity", "notion", "ai"])
    w.note("## Meeting Notes Automation\nDrop a meeting transcript (Zoom / Meet / Teams export, .txt, .docx or .pdf) into a Drive folder. "
           "Gemini writes the summary, decisions and action items with owners and due dates. Each task becomes a Notion card "
           "and attendees get a recap email.\n\n**Setup:** Google Drive (folder ID), Gemini, Notion (database ID), Gmail.",
           -40, -400, 560, 300, 4)
    t = w.node("New Transcript in Drive", "n8n-nodes-base.googleDriveTrigger", 1, 0, 0, {
        "pollTimes": {"item": [{"mode": "everyMinute"}]}, "triggerOn": "specificFolder",
        "folderToWatch": rl("REPLACE_WITH_DRIVE_FOLDER_ID"), "event": "fileCreated", "options": {}}, "drive")
    dl = w.node("Download File", "n8n-nodes-base.googleDrive", 3, 220, 0, {
        "operation": "download", "fileId": rl("={{ $json.id }}"),
        "options": {"googleFileConversion": {"conversion": {"docsToFormat": "text/plain"}}}}, "drive")
    w.link(t, dl)
    tx = w.node("Get Text", "n8n-nodes-base.extractFromFile", 1.1, 440, 0, {"operation": "text", "options": {}})
    w.link(dl, tx)
    x = w.node("Summarise Meeting", "@n8n/n8n-nodes-langchain.informationExtractor", 1.2, 660, 0, {
        "text": "={{ ($json.data || '').slice(0, 30000) }}",
        "schemaType": "fromJson",
        "jsonSchemaExample": json.dumps({
            "title": "Weekly ops sync", "summary": "3-5 sentence summary", "decisions": ["Move launch to 15 Jan"],
            "action_items": [{"task": "Send revised quote to client", "owner": "Sara", "due": "2026-12-05"}],
            "attendee_emails": ["sara@example.com"]}, indent=2),
        "options": {"systemPromptTemplate": "You are an executive assistant. From the transcript extract a crisp summary, "
                    "decisions actually made, and action items. Every action item needs an owner (use 'Unassigned' if unclear) "
                    "and a due date in YYYY-MM-DD only if one was said. Do not invent tasks."}})
    w.link(tx, x)
    w.gemini("Gemini", 660, 220, x, 0.1)
    sp = w.node("One Item per Task", "n8n-nodes-base.splitOut", 1, 920, -100, {
        "fieldToSplitOut": "output.action_items", "options": {}})
    w.link(x, sp)
    no = w.node("Create Notion Task", "n8n-nodes-base.notion", 2.2, 1140, -100, {
        "resource": "databasePage", "databaseId": rl("00000000000000000000000000000000", cached="REPLACE: your Tasks database"),
        "title": "={{ $json.task }}",
        "propertiesUi": {"propertyValues": [
            {"key": "Owner|rich_text", "textContent": "={{ $json.owner }}"},
            {"key": "Status|select", "selectValue": "To do"},
            {"key": "Due|date", "date": "={{ $json.due }}"}]},
        "options": {}}, "notion")
    w.link(sp, no)
    em = w.node("Email Recap", "n8n-nodes-base.gmail", 2.1, 920, 120, {
        "sendTo": "={{ ($json.output.attendee_emails || []).join(',') || 'REPLACE_ME@yourcompany.com' }}",
        "subject": "=Recap: {{ $json.output.title }}", "emailType": "html",
        "message": "=<h3>{{ $json.output.title }}</h3><p>{{ $json.output.summary }}</p>"
                   "<h4>Decisions</h4><ul>{{ $json.output.decisions.map(d => '<li>' + d + '</li>').join('') }}</ul>"
                   "<h4>Action items</h4><ul>{{ $json.output.action_items.map(a => '<li><b>' + a.owner + '</b>: ' + a.task + (a.due ? ' (due ' + a.due + ')' : '') + '</li>').join('') }}</ul>",
        "options": {"appendAttribution": False}}, "gmail")
    w.link(x, em)
    w.save("05-meeting-notes-to-tasks")


# ---------------------------------------------------------------- 06 LinkedIn content engine
def wf06():
    w = WF("06 · Daily LinkedIn Content Engine with Human Approval", ["portfolio", "marketing", "social", "ai"])
    w.note("## LinkedIn Content Engine\nEvery weekday at 8am: pull fresh industry news from RSS, Gemini picks the story your "
           "audience cares about and drafts a post in your voice. You get an email with **Approve / Decline** buttons; "
           "approved posts are published to LinkedIn and every draft is kept in a content sheet.\n\n"
           "**Setup:** RSS URL, Gemini, Gmail, Sheets (`Content`), LinkedIn.", -40, -400, 560, 300, 4)
    t = w.node("Weekdays 8am", "n8n-nodes-base.scheduleTrigger", 1.2, 0, 0, {
        "rule": {"interval": [{"field": "cronExpression", "expression": "0 8 * * 1-5"}]}})
    r = w.node("Read Industry News", "n8n-nodes-base.rssFeedRead", 1.1, 220, 0, {
        "url": "https://news.google.com/rss/search?q=AI+automation+small+business&hl=en-US&gl=US&ceid=US:en", "options": {}})
    w.link(t, r)
    top = w.node("Latest 8 Stories", "n8n-nodes-base.code", 2, 440, 0, {"jsCode": """// Newest first, de-duplicated by title, compact text for the model.
const seen = new Set();
const items = $input.all().map(i => i.json)
  .filter(a => a.title && !seen.has(a.title) && seen.add(a.title))
  .sort((a, b) => new Date(b.isoDate || b.pubDate) - new Date(a.isoDate || a.pubDate))
  .slice(0, 8);
return [{ json: { stories: items.map((a, i) => `${i + 1}. ${a.title} | ${a.link}`).join('\\n') } }];"""})
    w.link(r, top)
    wr = chain(w, "Write Post", 660, 0, "=Today's stories:\n{{ $json.stories }}",
               "You ghost-write LinkedIn posts for an AI automation engineer who helps small businesses and e-commerce brands. "
               "Pick the ONE story most useful to business owners. Write a post: strong first line (no clickbait), 3 short "
               "paragraphs, one concrete takeaway they can apply this week, a question at the end, max 1,100 characters, "
               "max 3 hashtags, no emojis at the start of lines, no 'In today's fast-paced world'.", parser=True)
    w.link(top, wr)
    w.gemini("Gemini", 580, 220, wr, 0.8)
    parser(w, "Post JSON", 760, 220, wr, {"story_title": "...", "source_url": "https://...", "post": "...",
                                          "alt_hooks": ["...", "..."]})
    sh = sheet_append(w, "Save Draft to Sheet", 900, 0, "Content", {
        "date": "={{ $today.toISODate() }}", "story": "={{ $json.output.story_title }}",
        "source": "={{ $json.output.source_url }}", "post": "={{ $json.output.post }}", "status": "Pending approval"})
    w.link(wr, sh)
    ap = w.node("Ask for Approval", "n8n-nodes-base.gmail", 2.1, 1120, 0, {
        "operation": "sendAndWait", "sendTo": "REPLACE_ME@yourcompany.com",
        "subject": "=Approve today's LinkedIn post? ({{ $('Write Post').item.json.output.story_title }})",
        "message": "={{ $('Write Post').item.json.output.post }}\n\nSource: {{ $('Write Post').item.json.output.source_url }}",
        "approvalOptions": {"values": {"approvalType": "double"}},
        "options": {"limitWaitTime": {"values": {"resumeAmount": 8, "resumeUnit": "hours"}}}}, "gmail")
    w.link(sh, ap)
    ok = w.node("Approved?", "n8n-nodes-base.if", 2.2, 1340, 0, {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                       "conditions": [{"id": "c1", "leftValue": "={{ $json.data.approved }}", "rightValue": "",
                                       "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                       "combinator": "and"}, "options": {}})
    w.link(ap, ok)
    li = w.node("Publish to LinkedIn", "n8n-nodes-base.linkedIn", 1, 1560, -80, {
        "person": "REPLACE_WITH_LINKEDIN_PERSON_ID", "text": "={{ $('Write Post').item.json.output.post }}",
        "additionalFields": {}}, "linkedin")
    w.link(ok, li, out=0)
    w.save("06-linkedin-content-engine")


# ---------------------------------------------------------------- 07 Support agent
def wf07():
    w = WF("07 · AI Customer Support Agent (Chat, FAQ Sheet, Human Hand-off)", ["portfolio", "support", "agent", "ai"])
    w.note("## AI Customer Support Agent\nA chat widget for your website. The agent answers from your FAQ / policy sheet "
           "(no made-up answers), remembers the conversation, and hands off to a human on Slack when it cannot help or the "
           "customer asks for a person.\n\n**Setup:** Gemini, Google Sheets (`FAQ` with columns question, answer), Slack. "
           "Embed with n8n's `@n8n/chat` widget.", -40, -420, 560, 300, 4)
    t = w.node("Website Chat", "@n8n/n8n-nodes-langchain.chatTrigger", 1.1, 0, 0, {
        "public": True, "mode": "hostedChat",
        "initialMessages": "Hi! I'm the virtual assistant. Ask me about orders, shipping, returns or our services.",
        "options": {"title": "Support", "subtitle": "Usually answers instantly", "inputPlaceholder": "Type your question..."}},
        webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "wf07-chat")))
    a = w.node("Support Agent", "@n8n/n8n-nodes-langchain.agent", 2.2, 300, 0, {
        "options": {"systemMessage": "You are the customer support assistant for {{COMPANY}}.\n"
                    "Rules:\n1. Always call the FAQ tool first and answer ONLY from what it returns. If the answer is not there, say so.\n"
                    "2. Never invent prices, delivery dates, discounts or policies.\n"
                    "3. If the customer is angry, asks for a human, or you cannot answer after one FAQ lookup, call the "
                    "'escalate_to_human' tool with a short summary, then tell them a team member will reply soon.\n"
                    "4. Be warm and brief (max 80 words). Reply in the customer's language.",
                    "maxIterations": 6}})
    w.link(t, a)
    w.gemini("Gemini", 160, 240, a, 0.2)
    w.node("Conversation Memory", "@n8n/n8n-nodes-langchain.memoryBufferWindow", 1.3, 320, 240,
           {"contextWindowLength": 10})
    w.link("Conversation Memory", a, kind="ai_memory")
    w.node("FAQ Lookup", "n8n-nodes-base.googleSheetsTool", 4.7, 480, 240, {
        "descriptionType": "manual",
        "toolDescription": "Returns all FAQ rows (question, answer) for the business. Call this before answering any question.",
        "documentId": SHEET_DOC, "sheetName": rl("FAQ", "name"), "options": {}}, "sheets")
    w.link("FAQ Lookup", a, kind="ai_tool")
    w.node("escalate_to_human", "n8n-nodes-base.slackTool", 2.3, 640, 240, {
        "descriptionType": "manual",
        "toolDescription": "Escalate the conversation to a human agent. Input: a one-paragraph summary of the customer's issue and any order number or email they gave.",
        "select": "channel", "channelId": rl("#support", "name"),
        "text": "=:raising_hand: *Chat needs a human*\n{{ $fromAI('summary', 'Summary of the issue, order number and contact details if given') }}",
        "otherOptions": {"includeLinkToWorkflow": False}}, "slack")
    w.link("escalate_to_human", a, kind="ai_tool")
    w.save("07-ai-support-agent")


if __name__ == "__main__":
    for f in (wf01, wf02, wf03, wf04, wf05, wf06, wf07):
        f()
