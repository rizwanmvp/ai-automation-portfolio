# Meeting Transcript → Summary, Tasks & Recap Email

> Meeting transcripts become a summary, decisions, Notion tasks with owners, and a recap email automatically.

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** 8

![Workflow in the n8n editor](canvas.png)

## The problem
After every meeting someone has to write notes, chase action items and email a recap. When nobody does it, tasks fall through the cracks.

## What it does
- Watches a Google Drive folder for new transcripts (Zoom, Meet, Teams exports, Google Docs)
- Gemini extracts summary, decisions and action items (owner + due date), and only real tasks
- Creates one Notion task per action item
- Emails a formatted recap to attendees

## Flow
```mermaid
flowchart LR
  n1(["New Transcript in Drive"])
  n2["Download File"]
  n3["Get Text"]
  n4["Summarise Meeting"]
  n5["Gemini"]
  n6["One Item per Task"]
  n7["Create Notion Task"]
  n8["Email Recap"]
  n1 --> n2
  n2 --> n3
  n3 --> n4
  n5 -.-> n4
  n4 --> n6
  n4 --> n8
  n6 --> n7
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
   - Google Drive (OAuth2)
   - Google Gemini API key
   - Notion
   - Gmail
3. Set the Drive folder ID in the trigger
4. Create a Notion database with properties: Name (title), Owner (text), Status (select), Due (date); share it with your integration and paste its ID
5. Set a fallback recipient in *Email Recap*
6. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** ~20-30 minutes per meeting.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
