import { spawn } from 'node:child_process';
import { createHmac, randomBytes } from 'node:crypto';
import { config } from './config.js';
export const sign = (secret, s) => createHmac('sha256', secret).update(s).digest('hex');
/** Starts one headless game process per match and hands out signed tickets for it. */
export class Hosts {
  constructor(log) { this.live = new Map(); this.log = log; this.next = config.portLo; }
  port() { const used = new Set([...this.live.values()].map((m) => m.port)); for (let i = 0; i <= config.portHi - config.portLo; i++) { const p = config.portLo + ((this.next - config.portLo + i) % (config.portHi - config.portLo + 1)); if (!used.has(p)) { this.next = p + 1; return p; } } return 0; }
  async start(m) {
    if (this.live.size >= config.maxMatches) throw new Error('All match servers are busy');
    const port = this.port(); if (!port) throw new Error('No free port'); const secret = randomBytes(24).toString('hex'); const cfg = { id: m.id, mode: m.mode, map: m.map, ranked: m.ranked, diff: m.diff ?? 'regular', bots: m.bots ?? true, players: m.players.map((p) => ({ uid: p.uid, name: p.name, team: p.team })), secret, ...(config.limit ? { limit: config.limit } : {}), ...(config.time ? { time: config.time } : {}), report: `http://127.0.0.1:${config.port}/internal/result` };
    const [cmd, ...args] = config.gameCmd; const child = spawn(cmd, [...args, '--', 'server', `port=${port}`, `cfg=${Buffer.from(JSON.stringify(cfg)).toString('base64')}`], { cwd: config.gameCwd, stdio: ['ignore', 'pipe', 'pipe'] }); const rec = { ...m, port, secret, child, at: Date.now() }; this.live.set(m.id, rec);
    child.on('exit', (code) => { this.live.delete(m.id); this.log('match ended', m.id, 'exit', code); }); const lines = (b) => { for (const l of b.toString().split('\n')) if (/READY|JOIN|LEAVE|RESULT|REPORT|FATAL|ERROR|EMPTY|STAT/.test(l)) this.log(`[${port}]`, l.slice(0, 220)); }; child.stderr.on('data', lines);
    await new Promise((ok, no) => { const t = setTimeout(() => no(new Error('Game server did not start')), 25000); child.on('error', (e) => { clearTimeout(t); this.live.delete(m.id); no(e); }); child.on('exit', () => { clearTimeout(t); no(new Error('Game server stopped')); }); child.stdout.on('data', (b) => { lines(b); if (b.toString().includes('READY')) { clearTimeout(t); ok(); } }); });
    return rec;
  }
  ticket(rec, uid) { const exp = Math.floor(Date.now() / 1000) + 900; // long enough for a slow phone to fetch the map first
    return `${uid}.${exp}.${sign(rec.secret, `${rec.id}.${uid}.${exp}`)}`; }
  /** verified callback from a finished match */
  verify(body, sig) { let j; try { j = JSON.parse(body); } catch { return null; } const rec = this.live.get(j.id); if (!rec || rec.done || sign(rec.secret, body) !== sig) return null; rec.done = true; return { rec, j }; }
  stop() { for (const r of this.live.values()) r.child.kill(); }
}
