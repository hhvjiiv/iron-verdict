// Stands in for the headless game in service tests: announces itself, "plays" a moment, reports a signed result and leaves.
import { createHmac } from 'node:crypto';
const arg = (k) => process.argv.find((a) => a.startsWith(k + '='))?.slice(k.length + 1); const cfg = JSON.parse(Buffer.from(arg('cfg'), 'base64').toString());
console.log(`READY port=${arg('port')} mode=${cfg.mode} map=${cfg.map} diff=${cfg.diff}`);
const post = (body, secret) => fetch(cfg.report, { method: 'POST', body, headers: { 'X-Signature': createHmac('sha256', secret).update(body).digest('hex') } });
setTimeout(async () => {
  const players = cfg.players.map((p, i) => ({ uid: p.uid, name: p.name, team: p.team, kills: 12 - i, deaths: 5 + i, assists: 2, score: 1500, heads: 3, win: p.team === 0, draw: false, strikes: 0, acc: 0.3 })); const body = JSON.stringify({ id: cfg.id, mode: cfg.mode, map: cfg.map, ranked: cfg.ranked, players });
  console.log('REPORT forged', (await post(body, 'not the secret')).status); console.log('REPORT', (await post(body, cfg.secret)).status); console.log('REPORT again', (await post(body, cfg.secret)).status); setTimeout(() => process.exit(0), 150);
}, 250);
