# AI Customer Support Agent (Chat, FAQ Sheet, Human Hand-off)

> A 24/7 website chat agent that answers only from your FAQ and hands off to a human on Slack when it should.

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** 6

![Workflow in the n8n editor](canvas.png)

## The problem
Customers ask the same 20 questions all day. Hiring for 24/7 cover is expensive, and generic chatbots make up answers.

## What it does
- Hosted chat (embeddable on any site with n8n's chat widget)
- AI agent (Gemini) with 10-message conversation memory
- Looks up the FAQ / policy Google Sheet before every answer and refuses to invent policies or prices
- Escalates to `#support` on Slack with a summary when the customer is upset, asks for a person, or the FAQ has no answer

## Flow
```mermaid
flowchart LR
  n1(["Website Chat"])
  n2["Support Agent"]
  n3["Gemini"]
  n4["Conversation Memory"]
  n5["FAQ Lookup"]
  n6["escalate_to_human"]
  n1 --> n2
  n3 -.-> n2
  n4 -.-> n2
  n5 -.-> n2
  n6 -.-> n2
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
   - Google Gemini API key
   - Google Sheets
   - Slack
3. Create a `FAQ` sheet tab with columns `question`, `answer` and paste the sheet ID
4. Replace `{{COMPANY}}` in the agent's system message
5. Activate the workflow and embed the chat URL or widget on your site
6. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** Handles 60-80% of routine questions instantly, day and night.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
