// Validates n8n workflow JSON files using n8n's own parameter logic (run inside the n8n container).
// usage: node validate_n8n.js /tmp/wf/*.json
// Checks: node type + typeVersion exist, unknown parameter keys, required-parameter issues, broken connections.
const fs = require('fs');
const path = require('path');
const base = '/usr/local/lib/node_modules/n8n/node_modules/';
const { NodeHelpers } = require(base + 'n8n-workflow');
const descs = [base + 'n8n-nodes-base/dist/types/nodes.json', base + '@n8n/n8n-nodes-langchain/dist/types/nodes.json']
  .flatMap(f => JSON.parse(fs.readFileSync(f)));

const pkgOf = t => t.startsWith('@n8n/n8n-nodes-langchain.') ? '@n8n/n8n-nodes-langchain.' : 'n8n-nodes-base.';
function findDesc(type, ver) {
  const short = type.replace(/^n8n-nodes-base\.|^@n8n\/n8n-nodes-langchain\./, '');
  return descs.find(d => (d.name === type || d.name === short || pkgOf(type) + d.name === type) &&
    (Array.isArray(d.version) ? d.version.includes(ver) : d.version === ver));
}

let bad = 0;
for (const file of process.argv.slice(2)) {
  const wf = JSON.parse(fs.readFileSync(file));
  const names = new Set(wf.nodes.map(n => n.name));
  const problems = [];
  for (const node of wf.nodes) {
    if (node.type === 'n8n-nodes-base.stickyNote') continue;
    // "<x>Tool" variants (e.g. googleSheetsTool) are generated at runtime from the base node.
    const isTool = /^n8n-nodes-base\..+Tool$/.test(node.type);
    const d = findDesc(isTool ? node.type.replace(/Tool$/, '') : node.type, node.typeVersion);
    if (!d) { problems.push(`${node.name}: unknown type/version ${node.type}@${node.typeVersion}`); continue; }
    const known = new Set(d.properties.map(p => p.name));
    if (isTool) { known.add('descriptionType'); known.add('toolDescription'); }
    for (const k of Object.keys(node.parameters || {})) if (!known.has(k)) problems.push(`${node.name}: unknown param "${k}"`);
    try {
      const resolved = NodeHelpers.getNodeParameters(d.properties, node.parameters || {}, true, false, node, d);
      const issues = NodeHelpers.getNodeParametersIssues(d.properties, { ...node, parameters: resolved }, d);
      if (issues && issues.parameters) for (const [k, v] of Object.entries(issues.parameters)) problems.push(`${node.name}: ${k} -> ${v.join('; ')}`);
    } catch (e) { problems.push(`${node.name}: check error ${e.message}`); }
  }
  for (const [from, outs] of Object.entries(wf.connections || {})) {
    if (!names.has(from)) problems.push(`connection from missing node "${from}"`);
    for (const arr of Object.values(outs)) for (const branch of arr) for (const c of branch || [])
      if (!names.has(c.node)) problems.push(`connection to missing node "${c.node}"`);
  }
  const connected = new Set(Object.keys(wf.connections || {}));
  Object.values(wf.connections || {}).forEach(o => Object.values(o).forEach(a => a.forEach(b => (b || []).forEach(c => connected.add(c.node)))));
  for (const n of wf.nodes) if (n.type !== 'n8n-nodes-base.stickyNote' && !connected.has(n.name)) problems.push(`${n.name}: not connected`);
  console.log(`${problems.length ? 'FAIL' : 'OK  '} ${path.basename(file)} (${wf.nodes.length} nodes)`);
  problems.forEach(p => console.log('     - ' + p));
  if (problems.length) bad++;
}
process.exit(bad ? 1 : 0);
