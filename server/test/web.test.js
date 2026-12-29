import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { request } from 'node:http';
import { Web } from '../src/web.js';
const dir = mkdtempSync(join(tmpdir(), 'iv-web-')); mkdirSync(join(dir, 'maps')); writeFileSync(join(dir, 'index.html'), '<!DOCTYPE html><html><head><title>x</title></head></html>'); writeFileSync(join(dir, 'index.js'), 'let a = 1;'.repeat(200)); writeFileSync(join(dir, 'maps/kasir.pck'), Buffer.alloc(70000, 7)); writeFileSync(join(tmpdir(), 'iv-secret.txt'), 'no');
const web = new Web(dir); const http = createServer((q, r) => { if (!web.handle(q, r)) { r.statusCode = 404; r.end(); } }); await new Promise((ok) => http.listen(0, '127.0.0.1', ok));
after(() => { http.close(); rmSync(dir, { recursive: true, force: true }); rmSync(join(tmpdir(), 'iv-secret.txt'), { force: true }); });
/** node's own request leaves the path as it is, fetch would tidy up the dots */
const get = (path, headers = {}, method = 'GET') => new Promise((ok, no) => { const r = request({ port: http.address().port, host: '127.0.0.1', path, headers, method, agent: false }, (a) => { const b = []; a.on('data', (d) => b.push(d)); a.on('end', () => ok({ code: a.statusCode, h: a.headers, body: Buffer.concat(b) })); }); r.on('error', no); r.end(); });
test('the page learns that its own address is the game server', async () => { const r = await get('/?x=1'); assert.equal(r.code, 200); assert.match(r.h['content-type'], /text\/html/); assert.match(r.body.toString(), /<head>\s*<meta name="iv-service" content="here">/); });
test('packs arrive whole, scripts arrive compressed', async () => { const p = await get('/maps/kasir.pck'); assert.equal(p.body.length, 70000); assert.equal(p.h['content-length'], '70000'); const j = await get('/index.js', { 'accept-encoding': 'gzip, br' }); assert.equal(j.h['content-encoding'], 'gzip'); assert.ok(j.body.length < 200); assert.equal((await get('/index.js')).body.length, 2000); });
test('an unchanged file is not sent twice', async () => { const a = await get('/maps/kasir.pck', {}, 'HEAD'); assert.equal(a.body.length, 0); const b = await get('/maps/kasir.pck', { 'if-none-match': `W/${a.h.etag}` }); assert.equal(b.code, 304); assert.equal(b.body.length, 0); });
test('nothing outside the folder is reachable', async () => { for (const p of ['/../iv-secret.txt', '/maps/../../iv-secret.txt', '/%2e%2e/iv-secret.txt', '//etc/passwd', '/maps', '/maps/']) assert.equal((await get(p)).code, 404, p); assert.equal((await get('/', {}, 'POST')).code, 404); });
