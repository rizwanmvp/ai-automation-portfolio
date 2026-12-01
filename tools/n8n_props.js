// Dev helper (runs inside the n8n container): print parameter names of a node type at a given version.
// usage: node n8n_props.js <typeSuffix>@<version> [...]
const fs = require('fs');
const base = '/usr/local/lib/node_modules/n8n/node_modules/';
const files = [base + 'n8n-nodes-base/dist/types/nodes.json', base + '@n8n/n8n-nodes-langchain/dist/types/nodes.json'];
const all = files.flatMap(f => JSON.parse(fs.readFileSync(f)));
for (const arg of process.argv.slice(2)) {
  const [name, ver] = arg.split('@');
  const d = all.find(x => (x.name === name || x.name.endsWith('.' + name)) &&
    (Array.isArray(x.version) ? x.version.includes(Number(ver)) : x.version === Number(ver)));
  if (!d) { console.log(`## ${arg}: NOT FOUND`); continue; }
  console.log(`## ${d.name}@${ver}`);
  const seen = new Set();
  for (const p of d.properties) {
    const show = p.displayOptions && p.displayOptions.show ? JSON.stringify(p.displayOptions.show).slice(0, 90) : '';
    let extra = '';
    if (p.type === 'options' && p.options) extra = ' [' + p.options.map(o => o.value).slice(0, 14).join('|') + ']';
    if (p.type === 'collection' || p.type === 'fixedCollection') extra = ' {' + (p.options || []).map(o => o.name).slice(0, 20).join(',') + '}';
    const key = p.name + show;
    if (seen.has(key)) continue; seen.add(key);
    console.log(`${p.name}:${p.type}${extra}${show ? '  show=' + show : ''}`);
  }
}
