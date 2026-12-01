# Daily LinkedIn Content Engine with Human Approval

> A daily, on-brand LinkedIn post drafted from fresh industry news, published only after you click Approve.

**Platform:** n8n (self-hosted or cloud) · **AI:** Google Gemini (free tier works) · **Nodes:** 10

![Workflow in the n8n editor](canvas.png)

## The problem
Consistent posting builds pipeline, but finding a topic and writing a post every day takes 45+ minutes, so it gets skipped.

## What it does
- Runs every weekday at 8am
- Reads an industry news RSS feed and keeps the 8 newest unique stories
- Gemini picks the most relevant story and writes a post plus alternative hooks
- Saves the draft to a content sheet
- Emails you Approve / Decline buttons (waits up to 8 hours)
- Approved posts are published to LinkedIn

## Flow
```mermaid
flowchart LR
  n1(["Weekdays 8am"])
  n2["Read Industry News"]
  n3["Latest 8 Stories"]
  n4["Write Post"]
  n5["Gemini"]
  n6["Post JSON"]
  n7["Save Draft to Sheet"]
  n8["Ask for Approval"]
  n9{{"Approved?"}}
  n10["Publish to LinkedIn"]
  n1 --> n2
  n2 --> n3
  n3 --> n4
  n5 -.-> n4
  n6 -.-> n4
  n4 --> n7
  n7 --> n8
  n8 --> n9
  n9 -->|true| n10
```
*Solid arrows = data flow; dotted arrows = AI model / memory / tools plugged into an AI node.*

## Setup (about 10 minutes)
1. In n8n: **Workflows → Import from file** → choose [`workflow.json`](workflow.json).
2. Create these credentials and select them on the nodes that show a warning:
   - Google Gemini API key
   - Google Sheets
   - Gmail
   - LinkedIn (OAuth2)
3. Swap the RSS URL for your niche (Google News search RSS works for any topic)
4. Edit the voice and audience in *Write Post*
5. Set your email in *Ask for Approval* and your LinkedIn person ID in *Publish to LinkedIn*
6. Click **Test workflow** with a sample, then **Activate**.

All IDs in the file are placeholders (`REPLACE_...`); no real credentials are included.

## Switching AI provider
Every AI step uses a single *Gemini* model sub-node. To use OpenAI, Claude or a local model, delete it and plug in the
matching chat-model node. Prompts and output schemas stay the same.

## Impact
**Time saved:** ~4 hours a week, with posts going out every weekday.

---
Part of the [AI Automation Portfolio](../../README.md) by **Rizwan Shoukat**, AI Automation Engineer @ Zoraivo.
