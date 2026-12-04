// Builds the installable version of Driftward into docs/, which GitHub Pages serves.
// It wraps driftward.html in a full page with an app manifest, icons and a service worker that keeps the game
// playable offline. The game itself is unchanged: saves stay in this device's localStorage.
// Run from the project folder after changing driftward.html: node tools/build-app.js
// (node tools/make-icons.js redraws the icons; they rarely change.)
//
// Test copies: node tools/build-app.js --test <name> [--label <Name>] [--src <file>] builds a separate copy into docs/<name>/,
// served at hrolfur1.github.io/driftward/<name>/, so a branch can be tried on a phone without touching the main app.
// It has its own home-screen name, service worker and cache. Rebuild the main app afterwards so its service worker
// knows to leave that folder alone. To build from another branch without switching to it:
//   git show iphone:driftward.html > ../iphone.html && node tools/build-app.js --test iphone --label iPhone --src ../iphone.html
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const root = path.join(__dirname, '..'), docs = path.join(root, 'docs');
const arg = name => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : null; };
const test = arg('test'), label = arg('label') || test;
if (test && !/^[a-z0-9-]+$/.test(test)) throw new Error('--test needs a lower-case folder name, like iphone');
const out = test ? path.join(docs, test) : docs;
const srcFile = arg('src') ? path.resolve(arg('src')) : path.join(root, 'driftward.html');
let src = fs.readFileSync(srcFile, 'utf8').replace(/\r\n/g, '\n');
// a test copy gets its own home-screen name, so it is not mistaken for the real app
if (test) src = src.replace(/(<meta name="apple-mobile-web-app-title" content=")[^"]*/, `$1Driftward ${label}`)
  .replace(/<title>[^<]*<\/title>/, `<title>Driftward (${label} test)</title>`);

// the page starts with its <title>, metas and font links; they go in <head>, everything else in <body>
const cut = src.indexOf('<style>');
if (cut < 0) throw new Error(path.basename(srcFile) + ' has no <style> block');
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
  name: test ? `Driftward (${label} test)` : 'Driftward', short_name: test ? `Driftward ${label}` : 'Driftward', id: './', start_url: './', scope: './',
  description: 'Trade, mine, explore and fight across a cluster of star systems.',
  display: 'standalone', display_override: ['fullscreen', 'standalone'], orientation: 'portrait',
  background_color: '#05070c', theme_color: '#05070c', categories: ['games'],
  icons: [
    { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
    { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
    { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }
  ]
};

// The main app's service worker covers the whole site, so it stays out of every test copy's folder.
const testDirs = test ? [] : fs.readdirSync(docs).filter(d => fs.existsSync(path.join(docs, d, 'sw.js'))).sort();
// Each copy deletes only its own old caches: the main app's are 'driftward-<version>', a test copy's 'dwtest-<name>-<version>'.
const prefix = test ? `dwtest-${test}-` : 'driftward-';

// The page comes from the network when there is one (so updates arrive), else from the cache.
// Icons and fonts come from the cache first. Each build changes VERSION, which replaces the old cache.
const sw = `// Driftward service worker, written by tools/build-app.js${test ? ` (test copy: ${test})` : ''}
const VERSION = '${version}', PREFIX = '${prefix}', CACHE = PREFIX + VERSION;
const SKIP = ${JSON.stringify(testDirs.map(d => d + '/'))};
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png'];
const mine = k => k.startsWith(PREFIX) && /^[0-9a-f]{10}$/.test(k.slice(PREFIX.length));
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => mine(k) && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
const timeout = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('timeout')), ms))]);
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url), scope = new URL(self.registration.scope);
  if (url.origin === scope.origin && SKIP.some(d => url.pathname.startsWith(scope.pathname + d))) return;
  if (req.mode === 'navigate') {
    e.respondWith(timeout(fetch(req), 4000).then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put('index.html', copy)); return res; })
      .catch(() => caches.match('index.html', { cacheName: CACHE })));
    return;
  }
  const fonts = url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com';
  if (url.origin !== self.location.origin && !fonts) return;
  e.respondWith(caches.match(req, { cacheName: CACHE }).then(hit => {
    const net = fetch(req).then(res => { if (res.ok || res.type === 'opaque') { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); } return res; });
    return hit || net;
  }));
});
`;

fs.mkdirSync(path.join(out, 'icons'), { recursive: true });
fs.writeFileSync(path.join(out, 'index.html'), page);
fs.writeFileSync(path.join(out, 'manifest.webmanifest'), JSON.stringify(manifest, null, 2) + '\n');
fs.writeFileSync(path.join(out, 'sw.js'), sw);
if (!test) fs.writeFileSync(path.join(out, '.nojekyll'), '');
for (const f of ['icon-192.png', 'icon-512.png', 'apple-touch-icon.png']) {
  if (test && fs.existsSync(path.join(docs, 'icons', f))) fs.copyFileSync(path.join(docs, 'icons', f), path.join(out, 'icons', f));
  if (!fs.existsSync(path.join(out, 'icons', f))) console.warn(`missing ${path.relative(root, path.join(out, 'icons', f))}: run node tools/make-icons.js`);
}
console.log(`${path.relative(root, out) || 'docs'}/ built${test ? ' (test copy)' : ''}, version ${version}${testDirs.length ? ', main app skips ' + testDirs.join(', ') : ''}`);
