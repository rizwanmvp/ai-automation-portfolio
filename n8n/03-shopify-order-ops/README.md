# Shopify Order Ops: AI Risk Check & Owner Alerts

> Every Shopify order logged, risk-checked by AI, and the owner notified, so risky cash-on-delivery orders get held before they ship.

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** 9

![Workflow in the n8n editor](canvas.png)

## The problem
Stores (especially cash-on-delivery markets) lose money on fake or failed-delivery orders, and owners spend time scanning each order by hand.

## What it does
- Triggers on every new Shopify order
- Reduces the huge Shopify payload to what ops needs
- Logs the order to a Google Sheet
- Gemini rates risk (COD + first order + high value, address mismatch, odd quantities) and explains why
- HIGH risk → Slack alert to hold the order; everything else → short Telegram note to the owner

## Flow
```mermaid
flowchart LR
  n1(["New Shopify Order"])
  n2["Shape Order"]
  n3["Log Order"]
  n4["AI Risk Check"]
  n5["Gemini"]
  n6["Risk JSON"]
  n7{{"High Risk?"}}
  n8["Hold Order (Slack)"]
  n9["Notify Owner (Telegram)"]
  n1 --> n2
  n2 --> n3
  n3 --> n4
  n5 -.-> n4
  n6 -.-> n4
  n4 --> n7
  n7 -->|true| n8
  n7 -->|false| n9
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
   - Shopify (Admin API access token)
   - Google Gemini API key
   - Google Sheets
   - Slack
   - Telegram bot
3. Create a Shopify custom app with `read_orders` scope and add the token in n8n
4. Create the `Orders` sheet tab and paste the sheet ID
5. Set your Telegram chat ID in *Notify Owner*
6. Tune the risk rules in the *AI Risk Check* system message for your market
7. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** Fewer failed COD deliveries plus ~30 minutes a day of manual order review.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
