import { createServer } from 'node:http';
import { connect } from 'node:net';
import { randomBytes } from 'node:crypto';
import { WebSocketServer } from 'ws';
import { config, MODES } from './config.js';
import { Store } from './db.js';
import { Hosts } from './hosts.js';
import { rate, split } from './rating.js';
import { Web } from './web.js';
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a); const id = (n = 6) => randomBytes(n).toString('hex'); const store = new Store(config.db); const hosts = new Hosts(log); const web = new Web(config.web);
/** uid -> connection */ const online = new Map(); const parties = new Map(); const rooms = new Map(); const queue = [];
const clean = (s) => String(s ?? '').replace(/[^\p{L}\p{N} _.\-]/gu, '').trim().slice(0, 16) || 'Operator'; const tx = (c, m) => { if (c?.ws.readyState === 1) c.ws.send(JSON.stringify(m)); }; const CODE = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const pub = (c) => ({ uid: c.uid, name: c.name, level: c.level, op: c.op }); const partyOf = (c) => parties.get(c.party); const members = (c) => partyOf(c)?.members ?? [c.uid];
// ---- friends
const status = (u) => { const c = online.get(u); return !c ? 'offline' : c.match ? 'in a match' : c.queued ? 'in queue' : c.room ? 'in a private room' : 'in the lobby'; };
const friendList = (uid) => store.q.friends.all(uid).map((f) => ({ ...f, online: online.has(f.uid), status: status(f.uid) })); const pushFriends = (uid) => { const c = online.get(uid); if (c) tx(c, { t: 'friends', list: friendList(uid), requests: store.q.requests.all(uid) }); }; const ripple = (uid) => { for (const f of store.q.friends.all(uid)) pushFriends(f.uid); };
// ---- parties
const pushParty = (p) => { const m = p.members.map((u) => online.get(u)).filter(Boolean).map(pub); for (const u of p.members) tx(online.get(u), { t: 'party', party: p.members.length > 1 ? { id: p.id, leader: p.leader, members: m } : null }); };
function leaveParty(c) { const p = partyOf(c); if (!p) return; unqueue(c); p.members = p.members.filter((u) => u !== c.uid); c.party = null; tx(c, { t: 'party', party: null }); if (!p.members.length) { parties.delete(p.id); return; } if (p.leader === c.uid) p.leader = p.members[0]; pushParty(p); }
// ---- private rooms
const pushRoom = (r) => { const m = r.members.map((u) => online.get(u)).filter(Boolean).map(pub); for (const u of r.members) tx(online.get(u), { t: 'room', room: { code: r.code, host: r.host, cfg: r.cfg, members: m } }); };
function leaveRoom(c) { const r = rooms.get(c.room); c.room = null; if (!r) return; r.members = r.members.filter((u) => u !== c.uid); tx(c, { t: 'room', room: null }); if (!r.members.length) { rooms.delete(r.code); return; } if (r.host === c.uid) r.host = r.members[0]; pushRoom(r); }
const roomCfg = (q = {}) => ({ mode: MODES[q.mode] ? q.mode : 'tdm', map: config.maps.includes(q.map) ? q.map : config.maps[0], bots: q.bots !== false, diff: ['recruit', 'regular', 'hardened', 'veteran'].includes(q.diff) ? q.diff : 'regular' });
// ---- queue
function unqueue(c) { const i = queue.findIndex((g) => g.uids.includes(c.uid)); if (i < 0) return; const [g] = queue.splice(i, 1); for (const u of g.uids) { const o = online.get(u); if (o) { o.queued = false; tx(o, { t: 'queue', off: true }); } } }
function enqueue(c, m) {
  if (!MODES[m.mode] || c.match) return; const p = partyOf(c); if (p && p.leader !== c.uid) return tx(c, { t: 'err', m: 'Only the party leader can start' }); unqueue(c); const uids = [...members(c)]; if (MODES[m.mode].teams && uids.length > MODES[m.mode].size) return tx(c, { t: 'err', m: 'Party is too large for this mode' });
  const ps = uids.map((u) => online.get(u)).filter(Boolean); const g = { uids, ps, mode: m.mode, ranked: !!m.ranked, map: m.map ?? 'auto', at: Date.now(), rating: ps.reduce((s, q) => s + q.rating, 0) / ps.length }; queue.push(g); for (const q of ps) q.queued = true;
}
/** groups compatible searches. the rating window opens with time so nobody waits forever */
function sweep() {
  const now = Date.now(); const buckets = new Map(); for (const g of queue) { const k = `${g.mode}:${g.ranked}`; if (!buckets.has(k)) buckets.set(k, []); buckets.get(k).push(g); }
  for (const gs of buckets.values()) {
    const M = MODES[gs[0].mode]; const need = M.size * Math.max(1, M.teams); gs.sort((a, b) => a.at - b.at);
    for (const lead of gs) {
      if (!queue.includes(lead)) continue; const wait = (now - lead.at) / 1000; const win = lead.ranked ? 120 + wait * 25 : 400 + wait * 80; const pick = [lead]; let n = lead.uids.length;
      for (const g of gs) if (g !== lead && queue.includes(g) && n + g.uids.length <= need && Math.abs(g.rating - lead.rating) < win && (g.map === 'auto' || lead.map === 'auto' || g.map === lead.map)) { pick.push(g); n += g.uids.length; }
      for (const g of pick) for (const q of g.ps) tx(q, { t: 'queue', mode: g.mode, ranked: g.ranked, found: n, need });
      if (n >= need || wait > (lead.ranked ? config.rankedFillAfter : config.fillAfter)) launch(pick, lead); break;
    }
  }
}
/** quick matches where everybody is still learning get the easiest AI operators, whatever their rating says */
const NEWCOMER = 3; const learning = (ps) => ps.length > 0 && ps.every((p) => (store.user(p.uid)?.matches ?? 0) < NEWCOMER);
async function launch(groups, lead) {
  for (const g of groups) queue.splice(queue.indexOf(g), 1); const M = MODES[lead.mode]; const all = groups.flatMap((g) => g.ps); for (const q of all) q.queued = false; const t = M.teams ? split(groups.map((g) => g.ps), M.size) : [all]; const players = (t ?? [all]).flatMap((x, i) => x.map((p) => Object.assign(p, { team: i })));
  const maps = config.maps; const want = groups.map((g) => g.map).find((k) => maps.includes(k)); const avg = players.reduce((s, p) => s + p.rating, 0) / players.length; await begin({ mode: lead.mode, map: want ?? maps[Math.floor(Math.random() * maps.length)], ranked: lead.ranked, diff: avg < 900 || (!lead.ranked && learning(players)) ? 'recruit' : avg < 1200 ? 'regular' : avg < 1500 ? 'hardened' : 'veteran', bots: true, players });
}
async function begin(m) {
  m.id = id(8); log('starting', m.mode, m.map, m.ranked ? 'ranked' : 'casual', 'players', m.players.length);
  try { const rec = await hosts.start(m); for (const p of m.players) { p.match = m.id; const host = config.publicHost || p.host.split(':')[0]; const url = p.web || p.secure ? (config.proxyMatches ? `${p.secure ? 'wss' : 'ws'}://${p.host}/m/${rec.port}` : `ws://${host}:${rec.port}`) : `udp://${host}:${rec.port}`; tx(p, { t: 'match', id: m.id, mode: m.mode, map: m.map, url, ticket: hosts.ticket(rec, p.uid) }); } rec.child.on('exit', () => { for (const p of m.players) if (p.match === m.id) { p.match = null; ripple(p.uid); } }); } catch (e) { log('launch failed', e.message); for (const p of m.players) { tx(p, { t: 'queue', off: true }); tx(p, { t: 'err', m: e.message }); } }
}
// ---- messages
const on = {
  ping: (c) => tx(c, { t: 'pong', online: online.size }), queue: enqueue, unqueue: (c) => unqueue(c), rename: (c, m) => { c.name = clean(m.name); store.q.rename.run(c.name, c.uid); ripple(c.uid); },
  friend_add(c, m) { const [n, tag] = String(m.tag ?? '').split('#'); if (!n || !/^[0-9a-f]{4,16}$/i.test(tag ?? '')) return tx(c, { t: 'err', m: 'Use the full tag, name#ID' }); const f = store.q.tag.all(n.trim(), tag.toLowerCase() + '%'); if (f.length !== 1 || f[0].uid === c.uid) return tx(c, { t: 'err', m: 'No operator with that tag' }); const h = store.q.fhas.get(c.uid, f[0].uid); if (h?.ok) return tx(c, { t: 'err', m: 'Already friends' }); if (h && h.a === f[0].uid) store.q.fok.run(f[0].uid, c.uid); else store.q.fadd.run(c.uid, f[0].uid); tx(c, { t: 'err', m: 'Request sent' }); pushFriends(c.uid); pushFriends(f[0].uid); },
  friend_accept(c, m) { store.q.fok.run(String(m.uid), c.uid); pushFriends(c.uid); pushFriends(String(m.uid)); }, friend_del(c, m) { store.q.fdel.run(c.uid, String(m.uid)); pushFriends(c.uid); pushFriends(String(m.uid)); },
  invite(c, m) { const o = online.get(String(m.uid)); if (!o || !store.q.fhas.get(c.uid, o.uid)?.ok) return; if (c.room) return tx(o, { t: 'invite', kind: 'room', from: c.uid, name: c.name, id: c.room, code: c.room }); if (!partyOf(c)) { const p = { id: id(), leader: c.uid, members: [c.uid] }; parties.set(p.id, p); c.party = p.id; } partyOf(c).invited ??= new Set(); partyOf(c).invited.add(o.uid); tx(o, { t: 'invite', kind: 'party', from: c.uid, name: c.name, id: c.party }); },
  join_party(c, m) { const p = parties.get(String(m.id)); if (!p || !p.invited?.has(c.uid) || p.members.length >= 4) return tx(c, { t: 'err', m: 'That party is no longer open' }); leaveParty(c); p.members.push(c.uid); p.invited.delete(c.uid); c.party = p.id; pushParty(p); }, leave_party: (c) => leaveParty(c),
  room_new(c, m) { leaveRoom(c); unqueue(c); let code; do code = Array.from(randomBytes(5), (b) => CODE[b % CODE.length]).join(''); while (rooms.has(code)); rooms.set(code, { code, host: c.uid, members: [...members(c)], cfg: roomCfg(m.cfg) }); for (const u of members(c)) { const q = online.get(u); if (q) q.room = code; } pushRoom(rooms.get(code)); },
  room_join(c, m) { const r = rooms.get(String(m.code ?? '').toUpperCase()); if (!r) return tx(c, { t: 'err', m: 'No room with that code' }); if (r.members.length >= 10) return tx(c, { t: 'err', m: 'Room is full' }); if (r.members.includes(c.uid)) return; leaveRoom(c); r.members.push(c.uid); c.room = r.code; pushRoom(r); }, room_leave: (c) => leaveRoom(c),
  room_cfg(c, m) { const r = rooms.get(c.room); if (r?.host === c.uid) { r.cfg = roomCfg(m.cfg); pushRoom(r); } },
  room_start(c) { const r = rooms.get(c.room); if (!r || r.host !== c.uid) return; const ps = r.members.map((u) => online.get(u)).filter(Boolean); const t = split(ps.map((p) => [p]), 5) ?? [ps]; begin({ ...r.cfg, ranked: false, private: true, players: MODES[r.cfg.mode].teams ? t.flatMap((x, i) => x.map((p) => Object.assign(p, { team: i }))) : ps }); },
  board: (c, m) => tx(c, { t: 'board', id: String(m.id), list: store.board(String(m.id)) }), report(c, m) { log('REPORT', c.uid, 'against', String(m.uid).slice(0, 20), String(m.why ?? '').slice(0, 120)); },
};
const http = createServer((req, res) => {
  if (req.url === '/health') { res.setHeader('content-type', 'application/json'); return res.end(JSON.stringify({ ok: true, online: online.size, matches: hosts.live.size, queued: queue.length })); }
  if (req.url === '/internal/result' && req.method === 'POST') { if (!/^(::ffff:)?127\.|^::1$/.test(req.socket.remoteAddress ?? '')) { res.statusCode = 403; return res.end(); } // only match servers on this machine
    let b = ''; req.on('data', (d) => { b += d; if (b.length > 1e5) req.destroy(); }); req.on('end', () => { const v = hosts.verify(b, String(req.headers['x-signature'] ?? '')); if (!v) { res.statusCode = 403; return res.end(); } settle(v.rec, v.j); res.end('ok'); }); return; }
  if (web.handle(req, res)) return;
  res.statusCode = 404; res.end();
});
function settle(rec, j) {
  const ps = j.players.map((p) => ({ ...store.user(p.uid), ...p })).filter((p) => p.rating !== undefined); if (ps.length && !rec.private) { const r = rate(ps, !!rec.ranked); for (const p of ps) { const q = r.get(p.uid); const flag = p.strikes > 120 || (p.kills > 15 && p.heads / p.kills > 0.85) || p.acc > 0.9 ? 1 : 0; store.q.result.run(q.rating, q.rank, p.kills, p.deaths, p.win ? 1 : 0, flag, p.uid); const c = online.get(p.uid); if (c) { c.rating = q.rating; c.rank = q.rank; tx(c, { t: 'result', rating: Math.round(q.rating), ...(rec.ranked ? { rank: q.rank } : {}) }); } } }
  store.q.match.run(rec.id, j.mode, j.map, rec.ranked ? 1 : 0, Math.floor(Date.now() / 1000), JSON.stringify(j.players)); log('settled', rec.id, ps.length, 'players');
}
const wss = new WebSocketServer({ noServer: true, maxPayload: 16384 });
http.on('upgrade', (req, sock, head) => {
  const m = /^\/m\/(\d{4,5})$/.exec(req.url ?? '');
  if (m) { // tunnel a match connection through the public port
    const port = Number(m[1]); if (![...hosts.live.values()].some((r) => r.port === port)) return sock.destroy(); const up = connect(port, '127.0.0.1', () => { up.write(`GET / HTTP/1.1\r\n${Object.entries(req.headers).map(([k, v]) => `${k}: ${v}`).join('\r\n')}\r\n\r\n`); if (head.length) up.write(head); sock.pipe(up).pipe(sock); }); sock.setNoDelay(true); up.setNoDelay(true); const end = () => { sock.destroy(); up.destroy(); }; up.on('error', end); sock.on('error', end); up.on('close', end); sock.on('close', end); return;
  }
  if (wss.clients.size >= config.maxPlayers) return sock.end('HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\n\r\n');
  wss.handleUpgrade(req, sock, head, (ws) => client(ws, req));
});
function client(ws, req) {
  let c = null; let budget = 40; const refill = setInterval(() => { budget = Math.min(40, budget + 10); }, 1000); const late = setTimeout(() => { if (!c) ws.close(); }, 45000); ws.on('error', () => {}); ws.alive = true; ws.on('pong', () => { ws.alive = true; }); // a phone can be busy loading for a while before it says hello
 
  ws.on('message', (raw) => {
    if (--budget < 0) return; let m; try { m = JSON.parse(raw.toString()); } catch { return; }
    if (!c) {
      if (m.t !== 'hello' || !/^[0-9a-f]{16}$/.test(m.uid ?? '') || !/^[0-9a-f]{32}$/.test(m.key ?? '')) return ws.close(); const u = store.login(m.uid, m.key, clean(m.name), Math.max(1, Math.min(150, m.level | 0)), String(m.op ?? 'vanguard').slice(0, 16)); if (!u || u.banned) { ws.send(JSON.stringify({ t: 'err', m: u ? 'This account is suspended' : 'Account key mismatch' })); ws.send(JSON.stringify({ t: 'bye', m: '' })); return ws.close(); }
      const old = online.get(m.uid); if (old) { tx(old, { t: 'bye', m: 'You are playing on another device or tab' }); old.ws.close(); }
      const secure = req.headers['x-forwarded-proto'] === 'https' || !!req.socket.encrypted; c = { ws, uid: u.uid, name: u.name, level: u.level, op: u.op, rating: u.rating, rank: u.rank, party: null, room: null, queued: false, match: null, host: req.headers.host ?? 'localhost', web: !!m.web, secure }; online.set(c.uid, c); clearTimeout(late); tx(c, { t: 'welcome', name: c.name, rating: Math.round(c.rating), online: online.size, friends: friendList(c.uid), requests: store.q.requests.all(c.uid) }); ripple(c.uid); return;
    }
    if (Object.hasOwn(on, m.t)) try { on[m.t](c, m); } catch (e) { log('bad message', m.t, e.message); }
  });
  ws.on('close', () => { clearInterval(refill); clearTimeout(late); if (c && online.get(c.uid) === c) { unqueue(c); leaveParty(c); leaveRoom(c); online.delete(c.uid); ripple(c.uid); } });
}
// browsers answer pings even while the game loads. who does not answer is gone, however quietly
const pulse = setInterval(() => { for (const ws of wss.clients) { if (!ws.alive) { ws.terminate(); continue; } ws.alive = false; ws.ping(); } }, 25000);
const timer = setInterval(sweep, 1000); http.listen(config.port, () => log(`service listening on ${config.port}, up to ${config.maxMatches} matches${config.web ? ', browser build at /' : ''}`)); const bye = () => { clearInterval(timer); clearInterval(pulse); hosts.stop(); store.close(); process.exit(0); }; process.on('SIGINT', bye); process.on('SIGTERM', bye);
