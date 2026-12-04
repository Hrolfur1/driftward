// Serves driftward.html for local testing at http://127.0.0.1:5175.
// The published artifact wraps the page in a doctype/head/body skeleton, so this does the same.
// The installable build in docs/ (node tools/build-app.js) is served at http://127.0.0.1:5175/app/.
// Run from the project folder: node tools/serve.js
const http = require('http'), fs = require('fs'), path = require('path');
const file = path.join(__dirname, '..', 'driftward.html'), docs = path.join(__dirname, '..', 'docs');
const port = Number(process.env.PORT) || 5175;
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.json': 'application/json' };
http.createServer((req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/app') { res.writeHead(301, { Location: '/app/' }); return res.end(); }
  if (url.startsWith('/app/')) {
    let p = path.normalize(path.join(docs, url.slice(5) || 'index.html'));
    // test copies live in folders such as docs/iphone/
    if (p.startsWith(docs) && fs.existsSync(p) && fs.statSync(p).isDirectory()) {
      if (!url.endsWith('/')) { res.writeHead(301, { Location: url + '/' }); return res.end(); }
      p = path.join(p, 'index.html');
    }
    if (!p.startsWith(docs) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end('Not found'); }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    return res.end(fs.readFileSync(p));
  }
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end('<!doctype html><html><head><meta charset="utf-8"></head><body>' + fs.readFileSync(file, 'utf8') + '</body></html>');
}).listen(port, '127.0.0.1', () => console.log(`Driftward at http://127.0.0.1:${port} (installable build at /app/)`));
