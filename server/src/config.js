import { randomBytes } from 'node:crypto';
import os from 'node:os';
const env = process.env;
/** how many matches this machine can carry: each wants about MB_PER_MATCH of memory and a tenth of a processor core */
const MB_PER_MATCH = 260;
function room() { const limit = process.constrainedMemory?.() || Infinity; const mb = Math.min(limit, os.totalmem()) / 1048576; return Math.max(1, Math.min(40, Math.floor((mb - 160) / MB_PER_MATCH), os.availableParallelism() * 6)); }
/** Everything is set through environment variables, see docs/SERVER.md */
export const config = {
  port: Number(env.PORT ?? 8900),
  db: env.DB_PATH ?? 'iron-verdict.db',
  // public host players use to reach game servers; empty means "same host the player used to reach this service"
  publicHost: env.PUBLIC_HOST ?? '',
  // when true, web clients are sent through this process (wss://host/m/<port>) so only one TLS port is needed
  proxyMatches: (env.PROXY_MATCHES ?? '1') === '1',
  web: env.WEB_DIR ?? '',                        // folder with the browser build, handed out at / when set
  maxPlayers: Number(env.MAX_PLAYERS ?? 300),    // connections at once
  gameCmd: (env.GAME_CMD ?? './iron-verdict-server.x86_64 --headless').split(' '),
  gameCwd: env.GAME_CWD ?? '.',
  portLo: Number(env.GAME_PORT_MIN ?? 20000), portHi: Number(env.GAME_PORT_MAX ?? 20099),
  maxMatches: Number(env.MAX_MATCHES ?? room()),
  fillAfter: Number(env.FILL_AFTER ?? 8),        // seconds before AI operators fill a quick match
  rankedFillAfter: Number(env.RANKED_FILL_AFTER ?? 25),
  limit: Number(env.MATCH_LIMIT ?? 0), time: Number(env.MATCH_TIME ?? 0),   // optional overrides, mainly for testing
  secret: env.SERVICE_SECRET ?? randomBytes(32).toString('hex'),
  maps: (env.MAPS ?? 'kasir,meridian,proving,foundry,whiteout').split(','),
};
export const MODES = { tdm: { teams: 2, size: 5 }, dom: { teams: 2, size: 5 }, hp: { teams: 2, size: 5 }, snd: { teams: 2, size: 5 }, ffa: { teams: 0, size: 8 } };
