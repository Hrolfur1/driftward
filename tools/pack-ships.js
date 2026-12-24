// Packs models/ships/*.glb and models/world/*.glb into driftward.html, between the SHIP-PACK markers, as
// one compressed block. Each model keeps its parts (one per mesh object, by name), and each part its
// triangles, normals, baked ambient occlusion and which of the six materials (paint, glass, glow, metal,
// window, solar) each triangle uses. Run after tools/blender-ships.py, tools/blender-world.py or after
// editing a model by hand.
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const root = path.join(__dirname, '..'), dirs = ['ships', 'world'].map(d => path.join(root, 'models', d));
const MATS = ['paint', 'glass', 'glow', 'metal', 'window', 'solar'];

function readGlb(file) {
  const b = fs.readFileSync(file);
  if (b.readUInt32LE(0) !== 0x46546c67) throw new Error(file + ' is not a .glb');
  let off = 12, json, bin;
  while (off < b.length) {
    const len = b.readUInt32LE(off), type = b.readUInt32LE(off + 4), data = b.subarray(off + 8, off + 8 + len);
    if (type === 0x4e4f534a) json = JSON.parse(data.toString('utf8')); else if (type === 0x004e4942) bin = data;
    off += 8 + len;
  }
  const comps = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
  const acc = i => {
    const a = json.accessors[i], v = json.bufferViews[a.bufferView], n = comps[a.type], start = (v.byteOffset || 0) + (a.byteOffset || 0);
    const T = { 5126: Float32Array, 5123: Uint16Array, 5125: Uint32Array, 5121: Uint8Array }[a.componentType];
    const stride = v.byteStride || n * T.BYTES_PER_ELEMENT, out = new Float32Array(a.count * n);
    for (let k = 0; k < a.count; k++) for (let c = 0; c < n; c++) {
      const o = start + k * stride + c * T.BYTES_PER_ELEMENT;
      let x = T === Float32Array ? bin.readFloatLE(o) : T === Uint16Array ? bin.readUInt16LE(o) : T === Uint32Array ? bin.readUInt32LE(o) : bin[o];
      if (a.normalized) x /= T === Uint16Array ? 65535 : T === Uint8Array ? 255 : 1;
      out[k * n + c] = x;
    }
    return { data: out, n };
  };
  // every mesh in the scene, with its node's transform, as a list of triangles per material for each part
  const parts = {};
  const mul = (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];
  const rotN = (m, p) => { const v = [m[0] * p[0] + m[4] * p[1] + m[8] * p[2], m[1] * p[0] + m[5] * p[1] + m[9] * p[2], m[2] * p[0] + m[6] * p[1] + m[10] * p[2]], l = Math.hypot(...v) || 1; return v.map(x => x / l); };
  const matOf = node => {
    if (node.matrix) return node.matrix;
    const [tx, ty, tz] = node.translation || [0, 0, 0], [qx, qy, qz, qw] = node.rotation || [0, 0, 0, 1], [sx, sy, sz] = node.scale || [1, 1, 1];
    return [(1 - 2 * (qy * qy + qz * qz)) * sx, 2 * (qx * qy + qz * qw) * sx, 2 * (qx * qz - qy * qw) * sx, 0,
            2 * (qx * qy - qz * qw) * sy, (1 - 2 * (qx * qx + qz * qz)) * sy, 2 * (qy * qz + qx * qw) * sy, 0,
            2 * (qx * qz + qy * qw) * sz, 2 * (qy * qz - qx * qw) * sz, (1 - 2 * (qx * qx + qy * qy)) * sz, 0, tx, ty, tz, 1];
  };
  const mm = (a, b) => { const o = new Array(16).fill(0); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return o; };
  const walk = (ni, parent) => {
    const node = json.nodes[ni], m = mm(parent, matOf(node));
    const pname = node.name || json.meshes[node.mesh || 0].name || 'main';
    if (node.mesh !== undefined) for (const pr of json.meshes[node.mesh].primitives) {
      const tris = parts[pname] || (parts[pname] = MATS.map(() => []));
      const name = pr.material !== undefined ? json.materials[pr.material].name : 'paint';
      const mi = Math.max(0, MATS.findIndex(k => name.toLowerCase().startsWith(k)));
      const pos = acc(pr.attributes.POSITION), nor = pr.attributes.NORMAL !== undefined ? acc(pr.attributes.NORMAL) : null;
      const col = pr.attributes.COLOR_0 !== undefined ? acc(pr.attributes.COLOR_0) : null;
      const idx = pr.indices !== undefined ? acc(pr.indices).data : Array.from({ length: pos.data.length / 3 }, (_, i) => i);
      const V = k => ({ p: mul(m, [pos.data[k * 3], pos.data[k * 3 + 1], pos.data[k * 3 + 2]]),
                        n: nor ? rotN(m, [nor.data[k * 3], nor.data[k * 3 + 1], nor.data[k * 3 + 2]]) : null,
                        ao: col ? (col.data[k * col.n] + col.data[k * col.n + 1] + col.data[k * col.n + 2]) / 3 : 1 });
      for (let t = 0; t < idx.length; t += 3) tris[mi].push([V(idx[t]), V(idx[t + 1]), V(idx[t + 2])]);
    }
    for (const c of node.children || []) walk(c, m);
  };
  const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  for (const ni of json.scenes[json.scene || 0].nodes) walk(ni, I);
  // .glb files are y-up (Blender's default export): turn them back to the game's model space (x forward, z up)
  for (const tris of Object.values(parts)) for (const list of tris) for (const tri of list) for (const v of tri) {
    const [x, y, z] = v.p; v.p = [x, -z, y]; if (v.n) { const [a, b2, c] = v.n; v.n = [a, -c, b2]; }
  }
  return parts;
}

// one model: vertices welded where position and normal agree (their occlusion averaged); positions as 16-bit fractions of
// the model's extent, normals and occlusion as bytes, triangles grouped by material
function encode(tris) {
  const all = tris.flat(), ext = [0, 1, 2].map(c => Math.max(1e-3, ...all.map(t => Math.max(...t.map(v => Math.abs(v.p[c]))))));
  const verts = [], map = new Map(), idx = [], groups = [];
  for (const list of tris) {
    const start = idx.length;
    for (const tri of list) {
      let n0 = null;
      if (tri.some(v => !v.n)) { const [a, b, c] = tri.map(v => v.p), u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], w = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
        n0 = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]; const l = Math.hypot(...n0) || 1; n0 = n0.map(x => x / l); }
      for (const v of tri) {
        const q = v.p.map((x, c) => Math.round(x / ext[c] * 4095) * 8), n = (v.n || n0).map(x => Math.round(x * 31) * 4), ao = Math.min(1, Math.max(0, v.ao));
        const key = q.join() + '|' + n.join();
        let i = map.get(key); if (i === undefined) { i = verts.length; map.set(key, i); verts.push([q, n, 0, 0]); }
        verts[i][2] += ao; verts[i][3]++; idx.push(i);
      }
    }
    groups.push(idx.length - start);
  }
  const nv = verts.length, buf = Buffer.alloc(nv * 6 + nv * 3 + nv + idx.length * (nv > 65535 ? 4 : 2));
  // stored a component at a time, each as the change from the vertex (or index) before, which compresses well
  let o = 0;
  for (let c = 0; c < 3; c++) { let prev = 0; for (const [q] of verts) { buf.writeInt16LE(((q[c] - prev + 32768) & 65535) - 32768, o); o += 2; prev = q[c]; } }
  for (let c = 0; c < 3; c++) for (const [, n] of verts) buf.writeInt8(n[c], o++);
  for (const [, , ao, k] of verts) buf[o++] = Math.round(ao / k * 255);
  let prev = 0;
  for (const i of idx) { const dlt = i - prev; prev = i; if (nv > 65535) { buf.writeInt32LE(dlt, o); o += 4; } else { buf.writeInt16LE(((dlt + 32768) & 65535) - 32768, o); o += 2; } }
  return { head: [nv, ...groups, ...ext.map(x => +x.toFixed(5))], buf };
}

const files = dirs.filter(d => fs.existsSync(d)).flatMap(d => fs.readdirSync(d).filter(f => f.endsWith('.glb')).sort().map(f => path.join(d, f)));
const index = {}, bufs = []; let at = 0;
for (const f of files) {
  const parts = readGlb(f), name = path.basename(f, '.glb');
  index[name] = Object.entries(parts).map(([pn, tris]) => {
    const { head, buf } = encode(tris), e = [pn, at, ...head]; bufs.push(buf); at += buf.length; return e;
  });
}
const packed = zlib.deflateRawSync(Buffer.concat(bufs), { level: 9 }).toString('base64');
const block = `// SHIP-PACK-BEGIN (written by tools/pack-ships.js from models/ships; do not edit by hand)\n` +
  `  const SHIP_PACK = { index: ${JSON.stringify(index)},\n    data: '${packed}' };\n  // SHIP-PACK-END`;
const file = path.join(root, 'driftward.html');
let src = fs.readFileSync(file, 'utf8');
const crlf = src.includes('\r\n'); src = src.replace(/\r\n/g, '\n');
const re = /\/\/ SHIP-PACK-BEGIN[\s\S]*?\/\/ SHIP-PACK-END/;
if (!re.test(src)) throw new Error('driftward.html has no SHIP-PACK markers');
src = src.replace(re, () => block);
fs.writeFileSync(file, crlf ? src.replace(/\n/g, '\r\n') : src);
console.log(`${files.length} models packed: ${(at / 1024).toFixed(0)} KB raw, ${(packed.length / 1024).toFixed(0)} KB in the page`);
if (process.argv.includes('--stats')) for (const [k, ps] of Object.entries(index)) for (const v of ps) console.log(k, v[0], 'verts', v[2], 'tris', v.slice(3, 9).reduce((a, b) => a + b, 0) / 3);
