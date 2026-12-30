import { createReadStream, readFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { extname, join } from 'node:path';
import { pipeline } from 'node:stream';
const TYPES = { '.html': 'text/html; charset=utf-8', '.txt': 'text/plain; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff': 'font/woff' };
const MANIFEST = { name: 'Iron Verdict', short_name: 'Iron Verdict', start_url: './', display: 'fullscreen', orientation: 'landscape', background_color: '#0B0D0F', theme_color: '#0B0D0F', icons: [{ src: 'icon-512.png', sizes: '512x512', type: 'image/png' }] };
// the first line tells the page that the address it came from is also its game server, the rest lets phones keep it on the home screen without browser bars
const HEAD = `<meta name="iv-service" content="here">
<link rel="manifest" href="app.webmanifest"><link rel="apple-touch-icon" href="icon-180.png"><link rel="icon" href="icon-180.png">
<meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black"><meta name="apple-mobile-web-app-title" content="Iron Verdict">`;
/** Hands out the browser build, so that one address is all a player needs. Only files found at start are ever served. */
export class Web {
  constructor(dir) {
    this.files = new Map(); if (!dir) return;
    for (const e of readdirSync(dir, { recursive: true, withFileTypes: true })) if (e.isFile()) { const file = join(e.parentPath, e.name); this.add('/' + file.slice(dir.length).replaceAll('\\', '/').replace(/^\/+/, ''), readFileSync(file), file); }
    const page = this.files.get('/index.html'); if (!page) throw new Error(`no index.html in ${dir}`);
    this.add('/index.html', Buffer.from(readFileSync(page.file, 'utf8').replace('<head>', `<head>\n${HEAD}`))); this.add('/app.webmanifest', Buffer.from(JSON.stringify(MANIFEST))); this.files.set('/', this.files.get('/index.html'));
  }
  /** small text stays in memory and travels compressed, everything else is read from disk when asked for */
  add(path, body, file) { const type = TYPES[extname(path)] ?? 'application/octet-stream', text = /^text|json/.test(type); this.files.set(path, { type, file, size: body.length, tag: `"${createHash('sha1').update(body).digest('base64url')}"`, body: text ? body : null, gz: text ? gzipSync(body, { level: 9 }) : null }); }
  /** true when the request was for one of the files */
  handle(req, res) {
    if (req.method !== 'GET' && req.method !== 'HEAD') return false;
    const f = this.files.get((req.url ?? '/').split('?')[0]); if (!f) return false;
    // names stay the same between versions, so browsers ask every time and get a short "unchanged" for what they have
    const h = { 'content-type': f.type, 'cache-control': 'no-cache', etag: f.tag, 'x-content-type-options': 'nosniff' };
    if ((req.headers['if-none-match'] ?? '').split(/,\s*/).some((t) => t.replace(/^W\//, '') === f.tag)) { res.writeHead(304, h); res.end(); return true; }
    const gz = f.gz && /\bgzip\b/.test(req.headers['accept-encoding'] ?? ''); if (f.gz) h.vary = 'accept-encoding'; if (gz) h['content-encoding'] = 'gzip';
    const body = gz ? f.gz : f.body; h['content-length'] = body ? body.length : f.size; res.writeHead(200, h);
    if (req.method === 'HEAD') res.end(); else if (body) res.end(body); else pipeline(createReadStream(f.file), res, () => {});
    return true;
  }
}
