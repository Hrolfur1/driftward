// Writes models/ships.json: every hull's outline and drawn parts, read from driftward.html,
// with mirrored parts already doubled, for tools/blender-ships.py to build 3D models from.
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..');
const src = fs.readFileSync(path.join(root, 'driftward.html'), 'utf8').replace(/\r\n/g, '\n');
const grab = (start, end) => {
  const a = src.indexOf(start); if (a < 0) throw new Error('not found: ' + start);
  const b = src.indexOf(end, a); return src.slice(a + start.length - 1, b + end.length - 1);
};
const SHIPS = new Function('return ' + grab('const SHIPS = [', '\n  ];'))();
const PM = new Function('return ' + grab('const PIRATE_MODELS = {', '\n  };'))();
const PK = new Function('const C = new Proxy({}, { get: () => "#888888" }); return ' + grab('const PIRATE_KIND = {', '\n  };'))();
const PIRATE_SHAPE = new Function('return ' + grab('const PIRATE_SHAPE = [', '];\n'))();
const mirrored = list => { const out = []; for (const e of list || []) { out.push(e); if (e[1] !== 0) { const m = e.slice(); m[1] = -e[1]; out.push(m); } } return out; };
const twin = (list, ys) => { const out = []; for (const e of list || []) { out.push(e); if (ys.some(i => e[i] !== 0)) { const m = e.slice(); for (const i of ys) m[i] = -m[i]; out.push(m); } } return out; };
function resolve(name, d, size) {
  const P = d.parts || {}, hull = d.shape || PIRATE_SHAPE, sides = [];
  for (const h of P.hulls || []) { if (h.some(p => p[1] < 0)) sides.push(h); else for (const my of [1, -1]) sides.push(h.map(([x, y]) => [x, y * my])); }
  const pair = list => (list || []).flatMap(p => [p, p.map(([x, y]) => [x, -y])]);
  let rear = 0; for (const [x] of hull) rear = Math.min(rear, x);
  return {
    name, size, hull, hulls: sides, wings: pair(P.wings ? [P.wings] : []), fins: pair(P.fins ? [P.fins] : []),
    engines: P.engines ? mirrored(P.engines) : ((d.size || 14) >= 14 ? [[rear * 0.92, -0.28, 0.15], [rear * 0.92, 0.28, 0.15]] : [[rear * 0.92, 0, 0.2]]),
    pods: mirrored(P.pods), radiators: mirrored(P.radiators), drills: mirrored(P.drills), armor: mirrored(P.armor),
    guns: mirrored(P.guns), hangars: mirrored(P.hangars), sails: mirrored(P.sails), spars: twin(P.spars, [1, 3]),
    masts: twin(P.masts, [1, 3]), decks: P.decks ? P.decks.flatMap(e => Math.abs(e[3]) > e[2] ? twin([e], [3, 4]) : [e]) : [],
    truss: P.truss || null, ring: P.ring || null, dish: P.dish || null, cutter: P.cutter || null,
    bridge: P.bridge || [0.38, 0, 0.6, 0.26]
  };
}
const out = [...SHIPS.map(d => resolve(d.id, d, d.size)),
  ...Object.entries(PM).map(([k, d]) => resolve('pirate-' + k, d, k === 'ace' ? 22 : (PK[k] && PK[k].size) || 20))];
fs.writeFileSync(path.join(root, 'models', 'ships.json'), JSON.stringify(out));
console.log(out.length + ' hulls written to models/ships.json');
