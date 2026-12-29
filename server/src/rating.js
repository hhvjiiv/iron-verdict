/** Elo between team averages with an individual performance share; seasonal rank points follow separately. */
export function rate(players, ranked) {
  const teams = new Map(); for (const p of players) { if (!teams.has(p.team)) teams.set(p.team, []); teams.get(p.team).push(p); }
  const avg = (t) => t.reduce((s, p) => s + p.rating, 0) / t.length; const all = [...teams.values()]; const out = new Map(); const mean = avg(players);
  for (const t of all) {
    const mine = avg(t); const others = all.filter((x) => x !== t); const opp = others.length ? others.reduce((s, x) => s + avg(x), 0) / others.length : mean - 40; const exp = 1 / (1 + 10 ** ((opp - mine) / 400));
    for (const p of t) { const s = p.draw ? 0.5 : p.win ? 1 : 0; const k = p.matches < 10 ? 48 : 28; const perf = Math.max(-0.25, Math.min(0.25, (p.kills - p.deaths) / 40)); const d = k * (s - exp + perf * 0.4); out.set(p.uid, { rating: Math.max(100, p.rating + d), rank: ranked ? Math.max(0, p.rank + Math.round((p.win ? 26 : p.draw ? 2 : -18) + perf * 24 + (exp < 0.5 && p.win ? 6 : 0))) : p.rank }); }
  }
  return out;
}
/** splits parties into two balanced teams, largest and strongest first */
export function split(groups, size) {
  const t = [[], []]; const sum = [0, 0]; for (const g of [...groups].sort((a, b) => b.length - a.length || b.reduce((s, p) => s + p.rating, 0) - a.reduce((s, p) => s + p.rating, 0))) { let i = t[0].length < t[1].length ? 0 : t[1].length < t[0].length ? 1 : sum[0] <= sum[1] ? 0 : 1; if (t[i].length + g.length > size) i = 1 - i; if (t[i].length + g.length > size) return null; for (const p of g) { t[i].push(p); sum[i] += p.rating; } }
  return t;
}
