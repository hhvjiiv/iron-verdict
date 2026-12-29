import { DatabaseSync } from 'node:sqlite';
import { createHash, timingSafeEqual } from 'node:crypto';
const sha = (s) => createHash('sha256').update(s).digest();
export class Store {
  constructor(path) {
    this.db = new DatabaseSync(path);
    this.db.exec(`PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
      CREATE TABLE IF NOT EXISTS users(uid TEXT PRIMARY KEY, key BLOB NOT NULL, name TEXT NOT NULL, level INT DEFAULT 1, op TEXT DEFAULT 'vanguard', rating REAL DEFAULT 1000, rank INT DEFAULT 0, kills INT DEFAULT 0, deaths INT DEFAULT 0, wins INT DEFAULT 0, matches INT DEFAULT 0, banned INT DEFAULT 0, flags INT DEFAULT 0, seen INT DEFAULT 0);
      CREATE TABLE IF NOT EXISTS friends(a TEXT, b TEXT, ok INT DEFAULT 0, PRIMARY KEY(a, b));
      CREATE TABLE IF NOT EXISTS matches(id TEXT PRIMARY KEY, mode TEXT, map TEXT, ranked INT, at INT, data TEXT);
      CREATE INDEX IF NOT EXISTS ix_rating ON users(rating DESC); CREATE INDEX IF NOT EXISTS ix_kills ON users(kills DESC); CREATE INDEX IF NOT EXISTS ix_tag ON users(name COLLATE NOCASE);`);
    this.q = {}; const p = (n, s) => { this.q[n] = this.db.prepare(s); };
    p('user', 'SELECT * FROM users WHERE uid=?'); p('add', 'INSERT INTO users(uid,key,name,level,op,seen) VALUES(?,?,?,?,?,?)'); p('touch', 'UPDATE users SET name=?, level=?, op=?, seen=? WHERE uid=?'); p('rename', 'UPDATE users SET name=? WHERE uid=?');
    p('friends', "SELECT u.uid, u.name, u.level, u.op, u.seen FROM friends f JOIN users u ON u.uid = CASE WHEN f.a=?1 THEN f.b ELSE f.a END WHERE (f.a=?1 OR f.b=?1) AND f.ok=1"); p('requests', 'SELECT u.uid, u.name FROM friends f JOIN users u ON u.uid=f.a WHERE f.b=? AND f.ok=0');
    p('fadd', 'INSERT OR IGNORE INTO friends(a,b,ok) VALUES(?,?,0)'); p('fok', 'UPDATE friends SET ok=1 WHERE a=? AND b=?'); p('fdel', 'DELETE FROM friends WHERE (a=?1 AND b=?2) OR (a=?2 AND b=?1)'); p('fhas', 'SELECT ok, a FROM friends WHERE (a=?1 AND b=?2) OR (a=?2 AND b=?1)');
    p('tag', 'SELECT uid, name FROM users WHERE name=? COLLATE NOCASE AND uid LIKE ? LIMIT 2'); p('result', 'UPDATE users SET rating=?, rank=?, kills=kills+?, deaths=deaths+?, wins=wins+?, matches=matches+1, flags=flags+? WHERE uid=?'); p('match', 'INSERT OR IGNORE INTO matches VALUES(?,?,?,?,?,?)');
    for (const [k, e] of Object.entries({ rating: 'CAST(rating AS INT)', kills: 'kills', wins: 'wins', kd: 'ROUND(kills*1.0/MAX(1,deaths),2)' })) p('b_' + k, `SELECT uid, name, level, ${e} AS v FROM users WHERE matches>0 AND banned=0 ORDER BY ${e} DESC, matches DESC LIMIT 100`);
  }
  /** first contact creates the account, afterwards the secret key must match */
  login(uid, key, name, level, op) {
    const now = Math.floor(Date.now() / 1000); let u = this.q.user.get(uid);
    if (!u) { this.q.add.run(uid, sha(key), name, level, op, now); u = this.q.user.get(uid); }
    else { if (!timingSafeEqual(Buffer.from(u.key), sha(key))) return null; this.q.touch.run(name, level, op, now, uid); u = { ...u, name, level, op }; }
    return u;
  }
  user(uid) { return this.q.user.get(uid); }
  board(id) { return (this.q['b_' + id] ?? this.q.b_rating).all().map((r, i) => ({ ...r, pos: i + 1 })); }
  close() { this.db.close(); }
}
