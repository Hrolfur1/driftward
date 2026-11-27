// Builds the installable version of Driftward into docs/, which GitHub Pages serves.
// It wraps driftward.html in a full page with an app manifest, icons and a service worker that keeps the game
// playable offline. The game itself is unchanged: saves stay in this device's localStorage.
// Run from the project folder after changing driftward.html: node tools/build-app.js
// (node tools/make-icons.js redraws the icons; they rarely change.)
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const root = path.join(__dirname, '..'), out = path.join(root, 'docs');
const src = fs.readFileSync(path.join(root, 'driftward.html'), 'utf8').replace(/\r\n/g, '\n');

// the page starts with its <title>, metas and font links; they go in <head>, everything else in <body>
const cut = src.indexOf('<style>');
if (cut < 0) throw new Error('driftward.html has no <style> block');
const head = src.slice(0, cut).trim(), body = src.slice(cut);

const page = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
${head}
<meta name="description" content="Trade, mine, explore and fight across a cluster of star systems.">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" href="icons/icon-192.png">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
</head>
<body>
${body}
<script>
// installed app: keep working offline, and ask the browser not to clear the save
if ('serviceWorker' in navigator) addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
</script>
</body>
</html>
`;
const version = crypto.createHash('sha256').update(page).digest('hex').slice(0, 10);

const manifest = {
  name: 'Driftward', short_name: 'Driftward', id: './', start_url: './', scope: './',
  description: 'Trade, mine, explore and fight across a cluster of star systems.',
  display: 'standalone', display_override: ['fullscreen', 'standalone'], orientation: 'portrait',
  background_color: '#05070c', theme_color: '#05070c', categories: ['games'],
  icons: [
    { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
    { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
    { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }
  ]
};

// The page comes from the network when there is one (so updates arrive), else from the cache.
// Icons and fonts come from the cache first. Each build changes VERSION, which replaces the old cache.
const sw = `// Driftward service worker, written by tools/build-app.js
const VERSION = '${version}', CACHE = 'driftward-' + VERSION;
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('driftward-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
const timeout = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('timeout')), ms))]);
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (req.mode === 'navigate') {
    e.respondWith(timeout(fetch(req), 4000).then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put('index.html', copy)); return res; })
      .catch(() => caches.match('index.html')));
    return;
  }
  const fonts = url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
  if (url.origin !== self.location.origin && !fonts) return;
  e.respondWith(caches.match(req).then(hit => {
    const net = fetch(req).then(res => { if (res.ok || res.type === 'opaque') { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); } return res; });
    return hit || net;
  }));
});
`;

fs.mkdirSync(path.join(out, 'icons'), { recursive: true });
fs.writeFileSync(path.join(out, 'index.html'), page);
fs.writeFileSync(path.join(out, 'manifest.webmanifest'), JSON.stringify(manifest, null, 2) + '\n');
fs.writeFileSync(path.join(out, 'sw.js'), sw);
fs.writeFileSync(path.join(out, '.nojekyll'), '');
for (const f of ['icon-192.png', 'icon-512.png', 'apple-touch-icon.png'])
  if (!fs.existsSync(path.join(out, 'icons', f))) console.warn('missing docs/icons/' + f + ': run node tools/make-icons.js');
console.log(`docs/ built, version ${version}`);
