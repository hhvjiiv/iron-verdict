import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { randomBytes } from 'node:crypto';
import { WebSocket } from 'ws';
const here = dirname(fileURLToPath(import.meta.url)); const PORT = 18000 + Math.floor(Math.random() * 900); let svc; let log = ''; const dir = mkdtempSync(join(tmpdir(), 'iv-')); const open = [];
class Client {
  constructor(name, uid = randomBytes(8).toString('hex'), key = randomBytes(16).toString('hex')) { Object.assign(this, { name, uid, key, inbox: [], waits: [] }); open.push(this); }
  connect() { this.ws = new WebSocket(`ws://127.0.0.1:${PORT}`); this.ws.on('message', (b) => { const m = JSON.parse(b); this.inbox.push(m); this.waits = this.waits.filter((w) => !w(m)); }); this.closed = new Promise((ok) => this.ws.on('close', ok)); return new Promise((ok) => this.ws.on('open', () => { this.send({ t: 'hello', uid: this.uid, key: this.key, name: this.name, level: 5, op: 'vanguard' }); ok(this); })); }
  send(m) { this.ws.send(JSON.stringify(m)); }
  /** first message of a type that satisfies the check, already received or still to come */
  want(t, ok = () => true) { const i = this.inbox.findIndex((m) => m.t === t && ok(m)); if (i >= 0) return Promise.resolve(this.inbox.splice(i, 1)[0]); return new Promise((res, rej) => { const timer = setTimeout(() => rej(new Error(`${this.name}: no "${t}" message. got ${JSON.stringify(this.inbox).slice(0, 400)}\n${log.slice(-600)}`)), 9000); this.waits.push((m) => { if (m.t !== t || !ok(m)) return false; clearTimeout(timer); this.inbox.splice(this.inbox.indexOf(m), 1); res(m); return true; }); }); }
}
const enter = async (n) => { const c = await new Client(n).connect(); c.hello = await c.want('welcome'); return c; };
before(async () => {
  svc = spawn(process.execPath, ['--disable-warning=ExperimentalWarning', join(here, '../src/index.js')], { env: { ...process.env, PORT: String(PORT), DB_PATH: join(dir, 'test.db'), GAME_CMD: `${process.execPath} ${join(here, 'stub-game.js')}`, FILL_AFTER: '1', RANKED_FILL_AFTER: '1', GAME_PORT_MIN: '21000', GAME_PORT_MAX: '21040' } });
  await new Promise((ok) => { const f = (b) => { log += b; if (log.includes('listening')) ok(); }; svc.stdout.on('data', f); svc.stderr.on('data', f); });
});
after(async () => { for (const c of open) c.ws?.terminate(); svc.kill(); await new Promise((ok) => svc.on('exit', ok)); rmSync(dir, { recursive: true, force: true }); });
test('an account belongs to whoever holds its key', async () => {
  const a = await enter('Keyholder'); a.ws.close(); await a.closed; const thief = new Client('Thief', a.uid); await thief.connect(); assert.match((await thief.want('err')).m, /key mismatch/); await thief.closed; const back = new Client('Keyholder', a.uid, a.key); await back.connect(); assert.equal((await back.want('welcome')).name, 'Keyholder');
});
test('friends, party and queue: a party lands on one team', async () => {
  const [a, b] = [await enter('Alpha'), await enter('Bravo')]; a.send({ t: 'friend_add', tag: `Bravo#${b.uid.slice(0, 5).toUpperCase()}` }); const req = await b.want('friends', (m) => m.requests?.length === 1); assert.equal(req.requests[0].uid, a.uid);
  b.send({ t: 'friend_accept', uid: a.uid }); const list = await a.want('friends', (m) => m.list.length === 1); assert.equal(list.list[0].name, 'Bravo'); assert.equal(list.list[0].online, true);
  a.send({ t: 'invite', uid: b.uid }); const inv = await b.want('invite'); assert.equal(inv.kind, 'party'); b.send({ t: 'join_party', id: inv.id }); const party = await a.want('party', (m) => m.party?.members.length === 2); assert.equal(party.party.leader, a.uid);
  b.send({ t: 'queue', mode: 'dom', ranked: false, map: 'auto' }); assert.match((await b.want('err')).m, /leader/); a.send({ t: 'queue', mode: 'dom', ranked: false, map: 'meridian' }); const [ma, mb] = await Promise.all([a.want('match'), b.want('match')]); assert.equal(ma.id, mb.id); assert.equal(ma.map, 'meridian'); assert.notEqual(ma.ticket, mb.ticket); assert.ok(ma.ticket.startsWith(a.uid));
  const [ra, rb] = await Promise.all([a.want('result'), b.want('result')]); assert.ok(ra.rating > 1000 && rb.rating > 1000, 'both were on the winning team'); assert.equal(ra.rank, undefined, 'casual matches do not touch rank');
});
test('strangers cannot join a party they were not invited to', async () => { const c = await enter('Charlie'); c.send({ t: 'join_party', id: 'nope' }); assert.match((await c.want('err')).m, /no longer open/); });
test('private room: code, settings, start', async () => {
  const [h, g] = [await enter('Host'), await enter('Guest')]; h.send({ t: 'room_new', cfg: { mode: 'snd', map: 'foundry', bots: true, diff: 'hardened' } }); const r = (await h.want('room', (m) => m.room)).room; assert.match(r.code, /^[A-Z2-9]{5}$/); g.send({ t: 'room_join', code: 'ZZZZZ' }); assert.match((await g.want('err')).m, /No room/);
  g.send({ t: 'room_join', code: r.code.toLowerCase() }); const both = (await h.want('room', (m) => m.room?.members.length === 2)).room; assert.equal(both.cfg.mode, 'snd'); g.send({ t: 'room_cfg', cfg: { mode: 'tdm' } }); g.send({ t: 'room_start' }); h.send({ t: 'room_cfg', cfg: { mode: 'hp', map: 'whiteout' } }); assert.equal((await g.want('room', (m) => m.room?.cfg.map === 'whiteout')).room.cfg.mode, 'hp', 'only the host changes settings');
  h.send({ t: 'room_start' }); const [mh, mg] = await Promise.all([h.want('match'), g.want('match')]); assert.equal(mh.id, mg.id); assert.equal(mh.mode, 'hp');
});
test('ranked: signed results move rank and reach the leaderboard, forged ones bounce', async () => {
  const [a, b] = [await enter('Winner'), await enter('Loser')]; a.send({ t: 'queue', mode: 'tdm', ranked: true, map: 'auto' }); b.send({ t: 'queue', mode: 'tdm', ranked: true, map: 'auto' }); const [ma, mb] = await Promise.all([a.want('match'), b.want('match')]); assert.equal(ma.id, mb.id, 'similar ratings meet'); const [ra, rb] = await Promise.all([a.want('result'), b.want('result')]); const [win, lose] = ra.rank > rb.rank ? [ra, rb] : [rb, ra]; assert.ok(win.rank > 15 && lose.rank === 0); assert.ok(win.rating > 1000 && lose.rating < 1000);
  a.send({ t: 'board', id: 'rating' }); const L = (await a.want('board')).list; assert.ok(L.length >= 4); for (let i = 1; i < L.length; i++) assert.ok(L[i - 1].v >= L[i].v); assert.match(log, /REPORT forged 403/); assert.match(log, /REPORT 200/); assert.match(log, /REPORT again 403/);
});
test('the first three quick matches are against the easiest AI operators', async () => {
  const c = await enter('Newcomer'); const seen = [];
  for (let i = 0; i < 4; i++) { const at = log.length; c.send({ t: 'queue', mode: 'ffa', ranked: false, map: 'kasir' }); await c.want('match'); await c.want('result'); seen.push(log.slice(at).match(/READY port=\d+ mode=ffa map=kasir diff=(\w+)/)?.[1]); await new Promise((ok) => setTimeout(ok, 400)); }
  assert.deepEqual(seen, ['recruit', 'recruit', 'recruit', 'regular']);
});
test('modes that do not exist are ignored', async () => { const c = await enter('Delta'); c.send({ t: 'queue', mode: 'br', ranked: false }); c.send({ t: 'ping' }); await c.want('pong'); assert.ok(!c.inbox.some((m) => m.t === 'queue' && !m.off)); const h = await (await fetch(`http://127.0.0.1:${PORT}/health`)).json(); assert.equal(h.ok, true); });
test('the same account on a second device replaces the first and says so', async () => { const a = await enter('Twice'); const b = new Client('Twice', a.uid, a.key); await b.connect(); await b.want('welcome'); assert.match((await a.want('bye')).m, /another device/); await a.closed; });
