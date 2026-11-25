// Serves driftward.html for local testing at http://127.0.0.1:5175.
// The published artifact wraps the page in a doctype/head/body skeleton, so this does the same.
// Run from the project folder: node tools/serve.js
const http = require('http'), fs = require('fs'), path = require('path');
const file = path.join(__dirname, '..', 'driftward.html');
const port = Number(process.env.PORT) || 5175;
http.createServer((req, res) => {
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end('<!doctype html><html><head><meta charset="utf-8"></head><body>' + fs.readFileSync(file, 'utf8') + '</body></html>');
}).listen(port, '127.0.0.1', () => console.log(`Driftward at http://127.0.0.1:${port}`));
