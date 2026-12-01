# AI Email Triage & Auto-Draft Replies

> Turns a messy inbox into a sorted one: every email labelled, leads and support drafted, the right people pinged.

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** 14

![Workflow in the n8n editor](canvas.png)

## The problem
Owners and small teams lose 1-2 hours a day reading, sorting and answering routine email. Leads wait hours for a reply and go cold.

## What it does
- Polls Gmail every minute for unread inbox mail
- Gemini classifies each email: sales lead, support, billing, promo or needs-human
- Applies the matching Gmail label
- Writes a reply for leads and support in the sender's language and saves it as a **draft** (a human still approves)
- Pings `#sales` for new leads and `#finance` for billing emails; marks promos as read

## Flow
```mermaid
flowchart LR
  n1(["New Email (Gmail)"])
  n2["Classify Email"]
  n3["Gemini"]
  n4["Label: Lead"]
  n5["Label: Support"]
  n6["Label: Billing"]
  n7["Label: Promo"]
  n8["Label: Needs Human"]
  n9["Draft Reply"]
  n10["Gemini (writer)"]
  n11["Save as Gmail Draft"]
  n12["Alert #sales"]
  n13["Alert #finance"]
  n14["Mark Promo as Read"]
  n1 --> n2
  n3 -.-> n2
  n2 -->|sales_lead| n4
  n2 -->|support| n5
  n2 -->|billing| n6
  n2 -->|spam_promo| n7
  n2 -->|other| n8
  n4 --> n9
  n4 --> n12
  n5 --> n9
  n10 -.-> n9
  n9 --> n11
  n6 --> n13
  n7 --> n14
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
   - Gmail (OAuth2)
   - Google Gemini API key (free tier, aistudio.google.com)
   - Slack
3. Create Gmail labels (Leads, Support, Billing, Promo, Needs Human) and paste their IDs into the five *Label* nodes
4. Pick your Slack channels in *Alert #sales* / *Alert #finance*
5. Edit the tone and sign-off in the *Draft Reply* system message
6. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** ~1 hour per person per day on a 60-100 email inbox.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
