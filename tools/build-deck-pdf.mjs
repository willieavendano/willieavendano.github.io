#!/usr/bin/env node
// Renders a reveal.js deck to a PDF, one slide per 16:9 page, with headless Chrome.
// Uses reveal's ?print-pdf mode and the DevTools protocol so the deck's own page size
// is kept (plain `chrome --print-to-pdf` forces US Letter). Serves the repo over http
// so absolute asset paths (/assets/…) resolve. Speaker notes are not printed.
//   node tools/build-deck-pdf.mjs <repo-relative-deck.html[?query]> <output.pdf> [more pairs…]
// Extra query parameters pass through to the deck, e.g. deck.html?coach=0.
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
if (args.length < 2 || args.length % 2 !== 0) {
  console.error('usage: node tools/build-deck-pdf.mjs <repo-relative-deck.html[?query]> <output.pdf> [more pairs…]');
  process.exit(1);
}

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
if (!fs.existsSync(CHROME)) { console.error('ERROR: Google Chrome not found at ' + CHROME); process.exit(1); }

const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.woff': 'font/woff',
  '.ttf': 'font/ttf', '.json': 'application/json'
};
const PORT = 8934, CDP_PORT = 9334;
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const file = path.join(root, rel);
  if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' });
  res.end(fs.readFileSync(file));
});
await new Promise(r => server.listen(PORT, '127.0.0.1', r));

const profile = fs.mkdtempSync(path.join(process.env.TMPDIR || '/tmp', 'deck-chrome-'));
const chrome = spawn(CHROME, ['--headless', '--disable-gpu', '--no-sandbox', `--user-data-dir=${profile}`,
  `--remote-debugging-port=${CDP_PORT}`, '--window-size=1600,1000', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

async function target() {
  for (let i = 0; i < 50; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json();
      const page = list.find(t => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch { /* not up yet */ }
    await sleep(200);
  }
  throw new Error('Chrome DevTools endpoint did not come up');
}

let failed = false;
try {
  const ws = new WebSocket(await target());
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0; const pending = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
  const send = (method, params = {}) => new Promise(r => { const n = ++id; pending.set(n, r); ws.send(JSON.stringify({ id: n, method, params })); });
  const evalJs = async (expr) => (await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result?.result?.value;
  await send('Page.enable'); await send('Runtime.enable');

  for (let i = 0; i < args.length; i += 2) {
    const [file, query = ''] = args[i].replace(/^\/+/, '').split('?');
    const out = path.resolve(args[i + 1]);
    if (!fs.existsSync(path.join(root, file))) { console.error(`ERROR: missing ${file}`); failed = true; continue; }
    const qs = ['print-pdf', query].filter(Boolean).join('&');
    await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/${file}?${qs}` });
    // wait for reveal's print layout, fonts, images and KaTeX
    let ready = false;
    for (let t = 0; t < 100 && !ready; t++) {
      await sleep(200);
      ready = await evalJs(`(document.readyState === 'complete' && document.querySelectorAll('.pdf-page').length > 0 &&
        [...document.images].every(im => im.complete)) ? document.fonts.ready.then(() => true) : false`);
    }
    if (!ready) { console.error(`ERROR: ${file}: print layout never appeared`); failed = true; continue; }
    await sleep(1500);
    const pages = await evalJs(`document.querySelectorAll('.pdf-page').length`);
    const res = await send('Page.printToPDF', { printBackground: true, preferCSSPageSize: true,
      marginTop: 0, marginBottom: 0, marginLeft: 0, marginRight: 0 });
    if (!res.result?.data) { console.error(`ERROR: ${file}: ${JSON.stringify(res.error)}`); failed = true; continue; }
    fs.writeFileSync(out, Buffer.from(res.result.data, 'base64'));
    console.log(`wrote ${out} (${pages} slides, ${(fs.statSync(out).size / 1024).toFixed(0)} KB)`);
  }
  ws.close();
} catch (e) {
  console.error('ERROR: ' + e.message); failed = true;
} finally {
  chrome.kill();
  server.close();
  await sleep(300);
  fs.rmSync(profile, { recursive: true, force: true });
}
if (failed) process.exit(1);
