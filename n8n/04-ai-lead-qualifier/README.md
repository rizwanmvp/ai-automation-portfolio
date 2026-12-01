# AI Lead Qualifier & Instant Follow-up

> Website enquiries scored, logged and answered in seconds; sales only spends time on hot leads.

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** 9

![Workflow in the n8n editor](canvas.png)

## The problem
Inbound leads sit in an inbox for hours. Sales wastes time on poor-fit enquiries, and good leads go to faster competitors.

## What it does
- Hosted n8n form (or swap for a webhook from your site, Typeform, Webflow, etc.)
- Gemini scores the lead 0-100 on fit, budget, urgency and legitimacy and writes a summary and a personal reply
- Every lead is added to the CRM sheet
- Hot → Slack ping + instant reply with booking link; Warm → instant reply; Cold → CRM only

## Flow
```mermaid
flowchart LR
  n1(["Enquiry Form"])
  n2["Score Lead"]
  n3["Gemini"]
  n4["Lead JSON"]
  n5["Add to CRM Sheet"]
  n6{{"Route by Tier"}}
  n7["Ping Sales"]
  n8["Reply to Lead"]
  n9["Cold: CRM only"]
  n1 --> n2
  n3 -.-> n2
  n4 -.-> n2
  n2 --> n5
  n5 --> n6
  n6 -->|Hot| n7
  n6 -->|Hot| n8
  n6 -->|Warm| n8
  n6 -->|Cold| n9
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
   - Google Gemini API key
   - Google Sheets
   - Slack
   - Gmail
3. Create a `Leads` sheet tab and paste the sheet ID
4. Edit the scoring criteria in *Score Lead* to match your offer
5. Replace the booking link in *Reply to Lead*
6. Optional: replace the form trigger with a Webhook node for your own website form
7. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** Reply time from hours to under a minute; ~5 hours a week of lead triage.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
