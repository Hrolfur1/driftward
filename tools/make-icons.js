// Draws Driftward's app icon and writes it as PNGs for the installable app (docs/icons).
// Pure Node: shapes are rasterised by hand with 4×4 supersampling and encoded with zlib.
// Run from the project folder: node tools/make-icons.js
const fs = require('fs'), path = require('path'), zlib = require('zlib');

// ---- PNG encoding
const CRC = new Uint32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc32 = buf => { let c = 0xffffffff; for (const b of buf) c = CRC[(c ^ b) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
function chunk(type, data) {
  const out = Buffer.alloc(12 + data.length), td = Buffer.concat([Buffer.from(type), data]);
  out.writeUInt32BE(data.length, 0); td.copy(out, 4); out.writeUInt32BE(crc32(td), 8 + data.length);
  return out;
}
function png(size, rgb) {
  const raw = Buffer.alloc(size * (size * 3 + 1));
  for (let y = 0; y < size; y++) { raw[y * (size * 3 + 1)] = 0; rgb.copy(raw, y * (size * 3 + 1) + 1, y * size * 3, (y + 1) * size * 3); }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(size, 0); ihdr.writeUInt32BE(size, 4); ihdr[8] = 8; ihdr[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}

// ---- the picture, in unit coordinates (0..1, y down)
const hex = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const smooth = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
function inPoly(x, y, pts) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
// the ship: a long wedge pointing up and to the right, in its own frame (nose at +x)
const ANG = -0.72, CX = 0.49, CY = 0.54, L = 0.31;
const HULL = [[1.25, 0], [0.55, 0.2], [-0.35, 0.3], [-0.9, 0.26], [-1.0, 0], [-0.9, -0.26], [-0.35, -0.3], [0.55, -0.2]];
const WING = [[0.05, 0.26], [-0.55, 0.72], [-0.82, 0.72], [-0.7, 0.24]];
const toShip = (x, y) => { const dx = (x - CX) / L, dy = (y - CY) / L, c = Math.cos(-ANG), s = Math.sin(-ANG); return [dx * c - dy * s, dx * s + dy * c]; };
const STARS = Array.from({ length: 90 }, (_, i) => { const r = n => (Math.sin(i * 12.9898 + n * 78.233) * 43758.5453) % 1; return [Math.abs(r(1)), Math.abs(r(2)), 0.25 + Math.abs(r(3)) * 0.75, Math.abs(r(4))]; });
function shade(x, y, px) {
  // space: deep navy, lighter toward the star in the lower left
  let c = mix(hex('#04060b'), hex('#101a30'), smooth(1.25, 0.1, Math.hypot(x - 0.05, y - 1.0)));
  for (const [sx, sy, b, t] of STARS) {
    const d = Math.hypot(x - sx, y - sy) / px;
    if (d < 1.6) c = mix(c, t < 0.3 ? hex('#ffd8a8') : hex('#dfe8ff'), b * (1 - d / 1.6) * 0.9);
  }
  // the star's glow and a planet's lit limb
  const g = Math.hypot(x + 0.05, y - 1.08);
  c = mix(c, hex('#ffb060'), 0.75 * Math.exp(-g * g / 0.045));
  c = mix(c, hex('#fff2d8'), 0.9 * Math.exp(-g * g / 0.006));
  const pd = Math.hypot(x - 1.15, y - 1.2) - 0.62;
  if (pd < 0) { c = mix(hex('#0a1220'), hex('#2a4a78'), smooth(-0.05, 0, pd) * 0.8); c = mix(c, hex('#9ac8ff'), smooth(-0.012, 0, pd) * 0.7); }
  // engine plume behind the ship
  const [u, v] = toShip(x, y);
  if (u < -0.9 && u > -2.6) { const k = Math.exp(-v * v / (0.02 + 0.03 * (-0.9 - u))) * smooth(-2.6, -1.0, u); c = mix(c, hex('#ffc88a'), 0.85 * k); c = mix(c, hex('#ffffff'), 0.7 * k * smooth(-1.3, -0.95, u)); }
  // wings, then the hull lit from the star (lower left): bright on that side, dark on the other
  const wing = inPoly(u, v, WING) || inPoly(u, -v, WING);
  if (wing) c = mix(hex('#2a3242'), hex('#6a7488'), smooth(0.7, -0.2, v));
  if (inPoly(u, v, HULL)) {
    c = mix(hex('#3a4458'), hex('#d8e2ee'), smooth(0.3, -0.3, v) * 0.85 + 0.1);
    if (Math.abs(v) < 0.026 && u > -0.8 && u < 0.4) c = mix(c, hex('#e3b467'), 0.85);
    const cn = ((u - 0.66) / 0.2) ** 2 + (v / 0.085) ** 2;
    if (cn < 1) c = mix(hex('#0c1a2e'), hex('#7ac8ff'), smooth(0.06, -0.08, v) * 0.8 + 0.1 * (1 - cn));
    const edge = Math.min(...HULL.map((p, i) => { const q = HULL[(i + 1) % HULL.length], dx = q[0] - p[0], dy = q[1] - p[1], t = Math.max(0, Math.min(1, ((u - p[0]) * dx + (v - p[1]) * dy) / (dx * dx + dy * dy))); return Math.hypot(u - p[0] - t * dx, v - p[1] - t * dy); }));
    if (edge < 0.03 && v > 0) c = mix(c, hex('#ffe2b0'), 0.6 * (1 - edge / 0.03));
  }
  return c;
}
function draw(size) {
  const out = Buffer.alloc(size * size * 3), S = 4, px = 1 / size;
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let r = 0, g = 0, b = 0;
    for (let sy = 0; sy < S; sy++) for (let sx = 0; sx < S; sx++) { const c = shade((x + (sx + 0.5) / S) / size, (y + (sy + 0.5) / S) / size, px); r += c[0]; g += c[1]; b += c[2]; }
    const i = (y * size + x) * 3, n = S * S;
    out[i] = Math.round(r / n); out[i + 1] = Math.round(g / n); out[i + 2] = Math.round(b / n);
  }
  return png(size, out);
}
const dir = path.join(__dirname, '..', 'docs', 'icons');
fs.mkdirSync(dir, { recursive: true });
for (const [name, size] of [['icon-512.png', 512], ['icon-192.png', 192], ['apple-touch-icon.png', 180]]) {
  fs.writeFileSync(path.join(dir, name), draw(size));
  console.log('wrote', name);
}
