# Tools

| File | Purpose |
|---|---|
| `build_workflows.py` | Generates all `n8n/*/workflow.json` from one source (shared Gemini model, credential placeholders, layout). |
| `build_docs.py` | Generates each workflow README; the Mermaid flow diagram is built from the real node connections. |
| `validate_n8n.js` | Validates workflows with n8n's own `NodeHelpers` (node versions, unknown or missing required parameters, broken links). |
| `n8n_props.js` | Prints a node's parameter names for a given version (helper used while authoring). |

```bash
python tools/build_workflows.py && python tools/build_docs.py
# validate inside an n8n container:
docker cp n8n/01-ai-email-triage/workflow.json n8n:/tmp/wf/01.json
docker cp tools/validate_n8n.js n8n:/tmp/val.js
docker exec n8n node /tmp/val.js /tmp/wf/*.json
```
