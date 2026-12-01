#!/bin/sh
# Local dev helper (inside the n8n container): re-import /tmp/wf/0*.json over the existing
# portfolio workflows (matched by name) and point Gemini nodes at the local Gemini credential.
set -e
n8n export:workflow --all --output=/tmp/exp_wf.json >/dev/null 2>&1
n8n export:credentials --all --output=/tmp/exp_cred.json >/dev/null 2>&1
node -e '
const fs=require("fs");
const wfs=JSON.parse(fs.readFileSync("/tmp/exp_wf.json"));
const creds=JSON.parse(fs.readFileSync("/tmp/exp_cred.json"));
const gem=creds.find(c=>c.type==="googlePalmApi");
fs.mkdirSync("/tmp/wf_local",{recursive:true});
for (const f of fs.readdirSync("/tmp/wf").filter(f=>/^0.*\.json$/.test(f))) {
  const w=JSON.parse(fs.readFileSync("/tmp/wf/"+f));
  const old=wfs.find(x=>x.name===w.name);
  if (old) w.id=old.id;
  if (gem) for (const n of w.nodes) if (n.credentials&&n.credentials.googlePalmApi) n.credentials.googlePalmApi={id:gem.id,name:gem.name};
  fs.writeFileSync("/tmp/wf_local/"+f,JSON.stringify(w));
  console.log(f, old?"update "+old.id:"new", gem?"gemini-cred linked":"no gemini cred");
}'
rm -f /tmp/exp_cred.json
for f in /tmp/wf_local/0*.json; do n8n import:workflow --input="$f" >/tmp/imp.log 2>&1; echo "$(basename $f): $(tail -n 1 /tmp/imp.log)"; done
