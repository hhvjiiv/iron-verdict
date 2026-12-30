class_name NetSession
extends RefCounted
## Authoritative netcode for one match. The host simulates every pawn from client commands, rewinds targets for lag compensation and
## streams quantised snapshots. Clients predict themselves, reconcile against acknowledgements and interpolate everyone else.
enum {HELLO, WELCOME, EV, SNAP, CMDS, REQ, PING, PONG, SHOT, VOICE, ROSTER, BYE}
const PROTO := 4; const DT := 1.0 / 60.0; const Q := 64.0; const GAP := 0.25; const SURF := ["", "concrete", "metal", "wood", "sand", "dirt", "snow", "fabric", "rubber", "tile", "glass", "gravel", "grass", "asphalt", "rock", "flesh"]
class Client:
	var link: NetLink; var peer := 0; var pawn: Pawn; var name := ""; var uid := ""; var queue: Array[Cmd] = []; var credit := 6.0; var got := 0; var ack := 0; var rtt := 0.08; var ok := false; var seen := {}; var t0 := 0.0; var budget := 60.0; var strikes := 0; var last_aim := Vector2.ZERO; var snaps := 0; var starve := 0; var loadout := {}; var level := 1; var level_ok := false; var last_rx := 0.0; var live := false; var fog := false; var age := 0.15; var eyes: Array[Vector3] = [] # live: its game is running, commands arrive. fog: it hides enemies that are not sent
signal ready_to_play(info: Dictionary)
signal lost(why: String)
signal client_joined(c: Client)
signal client_left(c: Client)
signal client_live(c: Client)
signal voice(pid: int, data: PackedByteArray)
var m: Match; var host := false; var links: Array[NetLink] = []; var link: NetLink; var clients := {}; var secret := ""; var hello := {}; var my_id := 0; var welcome := {}; var wids: Array = DB.W.keys(); var wall := 0.0; var accept := true; var max_players := 40; var backlog: Array = []; var verify: Callable
# client side
var hist: Array = []; var offs := 0.0; var off_n := 0; var delay := 0.1; var buf := {}; var rtt := 0.0; var smooth := Vector3.ZERO; var last_snap := 0.0; var ping_t := 0.0; var jitter := 0.0; var corrections := 0; var mism := 0; var dead := false
# ---- setup ------------------------------------------------------------------------------------
static func listen(ports := {"ws": 8910, "udp": 8910}) -> NetSession:
	var s := NetSession.new(); s.host = true
	for k in ports: var l := NetLink.serve(k, ports[k]); if l: s.add_link(l)
	return s if s.links.size() else null
func add_link(l: NetLink) -> void: links.append(l); l.left.connect(func(p: int) -> void: _drop(l, p, "left"))
static func join(l: NetLink, h: Dictionary) -> NetSession:
	var s := NetSession.new(); s.link = l; s.hello = h; h["proto"] = PROTO; h["fog"] = true; l.opened.connect(func() -> void: l.send(1, _pack(HELLO, h))); l.failed.connect(func(w: String) -> void: s.lost.emit(w)); l.left.connect(func(_p: int) -> void: s.dead = true; s.lost.emit("connection closed")); if l.ready_: l.send(1, _pack(HELLO, h))
	return s
func attach(mm: Match) -> void:
	m = mm; m.net = self; if host: return
	m.time = welcome.get("time", 0.0); m.state = welcome.get("state", "warmup"); for d in welcome.get("roster", []): _add(d)
	m.mode.pub = welcome.get("mode", {}); for e in backlog: _event(e)
	backlog.clear()
func _add(d: Dictionary) -> void:
	if m.pawns.has(int(d.id)): return
	var p := m.add_pawn({"id": int(d.id), "team": int(d.team), "name": String(d.name), "op": String(d.op), "bot": bool(d.bot), "local": int(d.id) == my_id, "loadout": d.get("loadout", {})}); p.kills = int(d.get("kills", 0)); p.deaths = int(d.get("deaths", 0)); p.score = int(d.get("score", 0)); if d.get("alive", false) and not p.local: p.spawn(d.pos, 0.0, d.loadout, m.time); m._on_ev("spawn", [p.id, d.pos, 0.0, d.loadout])
static func _pack(k: int, v: Variant) -> PackedByteArray: var b := PackedByteArray([k]); b.append_array(var_to_bytes(v)); return b
# ---- pump -------------------------------------------------------------------------------------
func poll(dt: float) -> void:
	wall += dt
	if host:
		for l in links:
			l.poll(); for q in l.take(): _host_rx(l, q[0], q[1])
		for id in clients.keys():
			var c: Client = clients[id]; c.budget = minf(240.0, c.budget + dt * 110.0); if not c.ok and wall - c.t0 > 8.0 or wall - c.last_rx > (12.0 if c.live else 60.0): _drop(c.link, c.peer, "timeout")
	elif link and not dead:
		link.poll(); for q in link.take(): _client_rx(q[1])
		ping_t -= dt; if ping_t <= 0.0 and my_id: ping_t = 0.5; link.send(1, _pack(PING, [wall, rtt]), false)
func _key(l: NetLink, p: int) -> String: return "%d:%d" % [links.find(l), p]
func client_of(pid: int) -> Client:
	for c in clients.values(): if c.pawn and c.pawn.id == pid: return c
	return null
# ---- host: receive ----------------------------------------------------------------------------
func _host_rx(l: NetLink, p: int, b: PackedByteArray) -> void:
	var k := _key(l, p); if b.is_empty() or b.size() > 8192: return
	if not clients.has(k): var n := Client.new(); n.link = l; n.peer = p; n.t0 = wall; n.last_rx = wall; clients[k] = n
	var c: Client = clients[k]; c.last_rx = wall; c.budget -= 1.0; if c.budget < 0.0: c.strikes += 1; if c.strikes > 400: _drop(l, p, "flood")
	if c.budget < 0.0: return
	match b[0]:
		HELLO: if not c.ok: _welcome(c, bytes_to_var(b.slice(1)))
		CMDS: if c.ok: _cmds(c, b)
		PING:
			var v: Variant = bytes_to_var(b.slice(1)); if v is Array and v.size() == 2 and v[1] is float: c.rtt = clampf(v[1], 0.0, 2.0) if v[1] > 0.0 else c.rtt; v = v[0]
			l.send(p, _pack(PONG, [v, m.time if m else 0.0]), false)
		VOICE: if c.pawn and b.size() < 1400: var o := PackedByteArray([VOICE, c.pawn.id & 255, c.pawn.id >> 8]); o.append_array(b.slice(1)); for q in clients.values(): if q.ok and q != c and q.pawn and (q.pawn.team == c.pawn.team or m.mode.info.teams == 0): q.link.send(q.peer, o, false)
		REQ: if c.ok: var r: Variant = bytes_to_var(b.slice(1)); if r is Array and r.size(): _request(c, r)
func _welcome(c: Client, h: Variant) -> void:
	if not h is Dictionary or h.get("proto", 0) != PROTO: c.link.send(c.peer, _pack(BYE, "version")); return
	if not accept: c.link.send(c.peer, _pack(BYE, "full")); return
	c.name = clean_name(String(h.get("name", "Operator"))); c.uid = String(h.get("uid", "")).left(40); c.level = int(h.get("level", 1)); c.loadout = sanitize(h.get("loadout", {})); c.fog = h.get("fog") is bool and h.fog; if verify.is_valid() and not verify.call(c, h): c.link.send(c.peer, _pack(BYE, "ticket")); return
	c.ok = true; client_joined.emit(c); if c.pawn == null: c.link.send(c.peer, _pack(BYE, "full")); return
	var r: Array = []; for p in m.pawns.values(): var d := m._pub(p); d["alive"] = p.alive; d["pos"] = p.global_position; r.append(d)
	var g: Array = []; for n in m.nades.values(): g.append(n)
	c.link.send(c.peer, _pack(WELCOME, {"id": c.pawn.id, "map": m.cfg.map, "mode_id": m.mode.id, "time": m.time, "state": m.state, "roster": r, "mode": m.mode.pub, "ranked": m.cfg.get("ranked", false), "warmup": m.cfg.get("warmup", 5.0), "snap": m.mode.full_state()}))
static func clean_name(s: String) -> String:
	var o := ""
	for ch in s.strip_edges(): if ch.unicode_at(0) >= 32 and ch.unicode_at(0) != 127 and not ch in "<>[]{}\\\"": o += ch
	return o.left(16) if o.length() else "Operator"
## a client may only field equipment that exists and fits the weapon class
static func sanitize(l: Variant) -> Dictionary:
	var o := {"op": "vanguard", "primary": {"id": "raven", "att": {}, "camo": ""}, "secondary": {"id": "warden", "att": {}, "camo": ""}, "lethal": "frag", "tactical": "flash", "perks": []}; if not l is Dictionary: return o
	if Outfit.OPERATORS.has(l.get("op", "")): o.op = l.op
	for k in ["primary", "secondary"]:
		var q: Variant = l.get(k); if not q is Dictionary or not DB.W.has(q.get("id", "")): continue
		if (DB.W[q.id].c == "PST") != (k == "secondary"): continue
		var a := {}; if q.get("att") is Dictionary: for s in q.att: var t: Variant = q.att[s]; if s in DB.SLOTS and t is String and DB.A.has(t) and DB.A[t].slot == s and DB.W[q.id].c in DB.A[t].get("for", []): a[s] = t
		o[k] = {"id": q.id, "att": a, "camo": q.camo if DB.CAMO.has(q.get("camo", "")) else ""}
	for k in [["lethal", "lethal"], ["tactical", "tactical"]]: var e: Variant = l.get(k[0]); if e is String and DB.EQUIP.has(e) and DB.EQUIP[e].slot == k[1]: o[k[0]] = e
	var used := {}; if l.get("perks") is Array: for p in l.perks: if p is String and DB.PERKS.has(p) and not used.has(DB.PERKS[p].slot): used[DB.PERKS[p].slot] = true; o.perks.append(p)
	return o
func _cmds(c: Client, b: PackedByteArray) -> void:
	var s := StreamPeerBuffer.new(); s.data_array = b; s.seek(1); if b.size() < 6: return
	var n := s.get_u8(); var base := s.get_u32(); if b.size() < 6 + n * 12 or n > 12: return
	for i in n:
		var q := Cmd.new(); q.seq = base + i; q.b = s.get_u16(); q.mx = clampf(s.get_8() / 127.0, -1, 1); q.mz = clampf(s.get_8() / 127.0, -1, 1); q.yaw = s.get_16() / 32767.0 * PI; q.pitch = clampf(s.get_16() / 32767.0 * PI, -1.5, 1.5); c.age = clampf(s.get_u16() / 1000.0, 0.0, 0.5); q.t = m.time - c.age; var pad := s.get_u16(); if pad != (q.b ^ 0x5A5A): c.strikes += 5; continue
		if q.seq <= c.got: continue
		c.got = q.seq; c.queue.append(q)
	if not c.live and c.got > 0: c.live = true; client_live.emit(c)
	while c.queue.size() > 14: c.queue.pop_front(); c.strikes += 1
func _request(c: Client, r: Array) -> void:
	match r[0]:
		"loadout": c.loadout = sanitize(r[1] if r.size() > 1 else {}); if c.pawn: c.pawn.loadout = c.loadout
		"streak": if c.pawn and r.size() > 2 and r[1] is String and r[1] in c.pawn.earned and r[2] is Vector3: c.pawn.earned.erase(r[1]); m.use_streak(c.pawn, r[1], (r[2] as Vector3).clamp(Vector3(-600, -50, -600), Vector3(600, 300, 600)))
		"mode": if c.pawn and r.size() > 1: m.mode.request(c.pawn, r.slice(1))
		"ping": if c.pawn and r.size() > 1 and r[1] is String: m.emit_ev("vo_sq", [c.pawn.id, String(r[1]).left(10)])
func _drop(l: NetLink, p: int, why: String) -> void:
	var k := _key(l, p); if not clients.has(k): return
	var c: Client = clients[k]; clients.erase(k); l.send(p, _pack(BYE, why)); l.kick(p); if c.ok: client_left.emit(c)
# ---- host: simulate ---------------------------------------------------------------------------
func run_remote(dt: float, frozen: bool) -> void:
	for c in clients.values():
		if not c.ok or c.pawn == null: continue
		# one tick of credit per server tick keeps a tampered clock from running faster than everyone else
		c.credit = minf(c.credit + 1.0, 10.0); var n := 1 if c.queue.size() < 4 else 2; if c.queue.size() > 9: n = 3
		if c.queue.is_empty(): c.starve += 1; continue
		c.starve = 0
		while n > 0 and c.queue.size() and c.credit >= 1.0:
			var q: Cmd = c.queue.pop_front(); n -= 1; c.credit -= 1.0; if frozen: q.b &= Cmd.CROUCH | Cmd.PRONE; q.mx = 0.0; q.mz = 0.0
			c.pawn.view_t = q.t; c.pawn.sim(q, DT); c.ack = q.seq; m._pawn_events(c.pawn)
func rewind(p: Pawn) -> Dictionary:
	## poses of everybody at the moment the shooter saw them
	var o := {}; var t: float = clampf(p.view_t, m.time - 0.30, m.time)
	for v in m.pawns.values():
		if v == p or not v.alive or v.history.size() < 2: continue
		var h: Array = v.history; var i := h.size() - 1; while i > 0 and h[i][0] > t: i -= 1
		var a: Array = h[i]; var b: Array = h[mini(i + 1, h.size() - 1)]; var k := clampf((t - float(a[0])) / maxf(0.001, float(b[0]) - float(a[0])), 0.0, 1.0); o[v.id] = {"p": (a[1] as Vector3).lerp(b[1], k), "y": lerp_angle(a[2], b[2], k), "s": a[3]}
	return o
# ---- host: send -------------------------------------------------------------------------------
func broadcast(msg: Array, to := 0, reliable := true) -> void:
	if not host or to == Match.NOBODY: return
	var b: PackedByteArray
	if msg[0] == "ev" and msg[1] == "shot": b = _enc_shot(msg[2]); reliable = false
	else: b = _pack(EV, msg)
	for c in clients.values():
		if not c.ok or c.pawn == null: continue
		if to > 0 and c.pawn.id != to: continue
		if to < 0 and c.pawn.id == -to: continue
		c.link.send(c.peer, b, reliable)
func _q3(s: StreamPeerBuffer, v: Vector3) -> void: s.put_16(clampi(roundi(v.x * 32.0), -32767, 32767)); s.put_16(clampi(roundi(v.y * 32.0), -32767, 32767)); s.put_16(clampi(roundi(v.z * 32.0), -32767, 32767))
func _g3(s: StreamPeerBuffer) -> Vector3: return Vector3(s.get_16(), s.get_16(), s.get_16()) / 32.0
func _enc_shot(a: Array) -> PackedByteArray:
	var s := StreamPeerBuffer.new(); s.put_u8(SHOT); s.put_u16(a[0]); s.put_u8(maxi(0, wids.find(a[1]))); s.put_u8(mini(a[2].size(), 12)); for i in mini(a[2].size(), 12): var h: Array = a[2][i]; _q3(s, h[0]); var n: Vector3 = h[1]; s.put_8(int(n.x * 127)); s.put_8(int(n.y * 127)); s.put_8(int(n.z * 127)); s.put_u8(maxi(0, SURF.find(h[2]))); s.put_u16(h[3])
	_q3(s, a[3]) # where it was fired from: whoever hears the shot may not know the shooter's place
	return s.data_array
func _dec_shot(b: PackedByteArray) -> Array:
	var s := StreamPeerBuffer.new(); s.data_array = b; s.seek(1); var id := s.get_u16(); var w: String = wids[mini(s.get_u8(), wids.size() - 1)]; var n := s.get_u8(); var o: Array = []; for i in n: var p := _g3(s); var nn := Vector3(s.get_8(), s.get_8(), s.get_8()); nn = nn.normalized() if nn.length() > 1.0 else Vector3.UP; var sf: String = SURF[mini(s.get_u8(), SURF.size() - 1)]; o.append([p, nn, sf, s.get_u16()])
	var r := [id, w, o]; if s.get_available_bytes() >= 6: r.append(_g3(s))
	return r
static func flags_of(p: Pawn) -> int: return int(p.alive) | int(p.sprinting) << 1 | int(p.floor_) << 2 | int(p.sliding > 0.0) << 3 | int(p.ads > 0.5) << 4 | int(p.rel_t > 0.0) << 5 | int(p.chute) << 6 | int(p.freefall) << 7 | int(not p.ladder.is_empty()) << 8 | p.stance << 9 | int(p.mantle > 0.0) << 11 | int(p.in_vehicle) << 12 | int(p.protect > 0.0) << 13
## anti wallhack: an enemy whom a player can neither see nor hear nor find on the radar is not sent at all, and the player's game hides him (Pawn.net_hidden)
func _visible(c: Client, v: Pawn) -> bool:
	var me := c.pawn; if not me.alive or not m.enemies(me, v) or c.seen.get(v.id, -9.0) > m.time: return true
	var d := me.global_position.distance_to(v.global_position); var scan: float = m.uav[me.team] if m.mode.info.teams else m.uav_ffa.get(me.id, 0.0)
	if d < 14.0 or m.time - float(m.pings.get(v.id, -99.0)) < 2.5 or (scan > m.time and not v.has("ghost")) or (v.move_noise > 0.15 and v.stance != Pawn.PRONE and d < (47.0 if me.has("tracker") else 30.0)): c.seen[v.id] = m.time + 0.3; return true
	# two sets of body points take turns: head and hips, then both shoulders, each from every place the eyes may be in. Chest, feet and where he is heading from here only
	var at := v.global_position + v.vel * 0.08; var up := Vector3(0, v.eye, 0); var o := c.eyes[0]; var see := false
	if (c.snaps + v.id) % 2:
		for e in c.eyes: see = see or m.los(e, at + up) or m.los(e, at + up * 0.45)
	else:
		var side := (at - o).cross(Vector3.UP).normalized() * 0.33
		for e in c.eyes: see = see or m.los(e, at + up * 0.75 + side) or m.los(e, at + up * 0.75 - side)
		for q: Vector3 in [at + up * 0.72, at + up * 0.08, at + up + v.vel * 0.2, at + up * 0.6 + v.vel * 0.35]: see = see or m.los(o, q)
	if see: c.seen[v.id] = m.time + 1.0
	return see
## where a player's eyes may be once this snapshot is on the screen: here, further along, a step to either side or higher up, as far as walls allow
func _eyes(c: Client) -> void:
	var p := c.pawn; var o := p.eye_pos(); var l := clampf(c.age + c.rtt * 0.5 + 0.05, 0.15, 0.5); var r := p.right() * clampf(l * 4.6, 0.7, 1.8); c.eyes = [o]
	for d: Vector3 in [p.vel * l, r, -r, Vector3(0, 0.6, 0)]:
		if d.length() < 0.1: continue
		var h := m.space.intersect_ray(PhysicsRayQueryParameters3D.create(o, o + d, 1)); c.eyes.append(o + d if h.is_empty() else (h.position as Vector3) - d.normalized() * 0.12)
## games up to version 1.1.0 leave an enemy running on the spot where they last heard of him. They are told that he stands deep below the map: out of sight, out of reach, and nothing given away
func _park(s: StreamPeerBuffer, v: Pawn) -> void:
	s.put_u16(v.id); s.put_u16(5); s.put_16(0); s.put_16(-4000); s.put_16(0); s.put_u8(0)
	for i in 4: s.put_8(0)
	s.put_u8(100); s.put_u8(v.cur)
func send_snapshots() -> void:
	for c in clients.values():
		if not c.ok or c.pawn == null: continue
		c.snaps += 1; var s := StreamPeerBuffer.new(); var p: Pawn = c.pawn; var g := p.gun(); s.put_u8(SNAP); s.put_float(m.time); s.put_u32(c.ack); s.put_u16(flags_of(p)); s.put_float(p.global_position.x); s.put_float(p.global_position.y); s.put_float(p.global_position.z); s.put_float(p.vel.x); s.put_float(p.vel.y); s.put_float(p.vel.z)
		s.put_u8(clampi(ceili(p.hp), 0, 255)); s.put_u8(clampi(int(p.armor), 0, 255)); s.put_u8(clampi(int(p.helmet), 0, 255)); s.put_u8(clampi(int(p.sliding * 200), 0, 255)); s.put_u8(p.cur); s.put_u16(g.get("mag", 0)); s.put_u16(g.get("res", 0)); s.put_u8(p.lethal_n << 4 | p.tact_n); s.put_u16(p.shots & 0xFFFF); s.put_u8(clampi(c.queue.size(), 0, 255))
		var at := s.get_position(); s.put_u8(0); var n := 0; if p.alive: _eyes(c)
		for v in m.pawns.values():
			if v == p or not v.alive: continue
			var d: float = p.global_position.distance_to(v.global_position); if m.pawns.size() > 16 and d > 90.0 and (c.snaps + v.id) % 4 != 0: continue
			if not _visible(c, v):
				if not c.fog: _park(s, v); n += 1
				continue
			s.put_u16(v.id); s.put_u16(flags_of(v)); s.put_16(clampi(roundi(v.global_position.x * 50.0), -32767, 32767)); s.put_16(clampi(roundi(v.global_position.y * 100.0), -32767, 32767)); s.put_16(clampi(roundi(v.global_position.z * 50.0), -32767, 32767)); s.put_u8(int(wrapf(v.yaw, 0, TAU) / TAU * 255.99)); s.put_8(int(v.pitch / 1.5 * 127)); s.put_8(clampi(roundi(v.vel.x * 10), -127, 127)); s.put_8(clampi(roundi(v.vel.y * 6), -127, 127)); s.put_8(clampi(roundi(v.vel.z * 10), -127, 127)); s.put_u8(clampi(int(v.hp), 0, 255)); s.put_u8(v.cur); n += 1; if n >= 60: break
		s.seek(at); s.put_u8(n); c.link.send(c.peer, s.data_array, false)
		if c.snaps % 40 == 0: p.ping = int(c.rtt * 1000)
	if m.tick % 60 == 0: broadcast(["roster", m.pawns.values().map(func(p: Pawn) -> Array: return [p.id, p.kills, p.deaths, p.assists, p.score, p.ping, p.caps])], 0, false)
# ---- client -----------------------------------------------------------------------------------
func request(r: Array) -> void: if link: link.send(1, _pack(REQ, r))
func send_voice(b: PackedByteArray) -> void: if link and my_id: var o := PackedByteArray([VOICE]); o.append_array(b); link.send(1, o, false)
func _client_rx(b: PackedByteArray) -> void:
	if b.is_empty(): return
	match b[0]:
		WELCOME: welcome = bytes_to_var(b.slice(1)); my_id = int(welcome.id); ready_to_play.emit(welcome)
		BYE: dead = true; lost.emit(String(bytes_to_var(b.slice(1))))
		PONG: var r: Array = bytes_to_var(b.slice(1)); var w := wall - float(r[0][0] if r[0] is Array else r[0]); rtt = w if rtt == 0.0 else lerpf(rtt, w, 0.2)
		EV:
			var e: Array = bytes_to_var(b.slice(1))
			if m == null: backlog.append(e)
			else: _event(e)
		SHOT: if m and m.map: m._on_ev("shot", _dec_shot(b))
		SNAP: if m and m.map: _snap(b)
		VOICE: if b.size() > 3: voice.emit(b[1] | b[2] << 8, b.slice(3))
func _event(e: Array) -> void:
	match e[0]:
		"ev":
			if e[1] == "kill" or e[1] == "spawn": buf.erase(int(e[2][0])) # the places of the last life are over
			m._on_ev(e[1], e[2])
		"mode": m.mode.pub = e[1]; m.mode.sync(e[1]); m.event.emit("mode", [e[1]])
		"join": _add(e[1])
		"leave": buf.erase(int(e[1])); m.remove_pawn(int(e[1]))
		"roster": for r in e[1]: if m.pawns.has(r[0]): var p: Pawn = m.pawns[r[0]]; p.kills = r[1]; p.deaths = r[2]; p.assists = r[3]; p.score = r[4]; p.ping = r[5]; p.caps = r[6]
func _snap(b: PackedByteArray) -> void:
	var s := StreamPeerBuffer.new(); s.data_array = b; s.seek(1); var t := s.get_float(); if t < last_snap - 0.001: return
	# keep a smoothed estimate of server time and size the interpolation delay from observed jitter
	var o := t - wall; if off_n == 0 or absf(o - offs) > 0.5: offs = o; m.time = t
	jitter = lerpf(jitter, absf(o - offs), 0.08); offs = lerpf(offs, o, 0.06); off_n += 1; delay = lerpf(delay, clampf(0.075 + jitter * 2.5, 0.085, 0.24), 0.05); last_snap = t; var ack := s.get_u32(); var f := s.get_u16(); var pos := Vector3(s.get_float(), s.get_float(), s.get_float()); var vel := Vector3(s.get_float(), s.get_float(), s.get_float()); var me := m.me; var hp := s.get_u8(); var ar := s.get_u8(); var he := s.get_u8(); var sl := s.get_u8(); var cur := s.get_u8(); var mag := s.get_u16(); var res := s.get_u16(); var eq := s.get_u8(); s.get_u16(); s.get_u8()
	if me: _reconcile(me, ack, f, pos, vel, sl / 200.0); me.hp = float(hp) if me.alive else 0.0; me.armor = ar; me.helmet = he; me.lethal_n = mini(me.lethal_n, eq >> 4) if me.throw_t > 0.0 else eq >> 4; me.tact_n = mini(me.tact_n, eq & 15) if me.throw_t > 0.0 else eq & 15; _ammo(me, cur, mag, res)
	var n := s.get_u8()
	for i in n:
		var id := s.get_u16(); var fl := s.get_u16(); var p := Vector3(s.get_16() / 50.0, s.get_16() / 100.0, s.get_16() / 50.0); var y := s.get_u8() / 256.0 * TAU; var pt := s.get_8() / 127.0 * 1.5; var v := Vector3(s.get_8() / 10.0, s.get_8() / 6.0, s.get_8() / 10.0); var h := s.get_u8(); var cu := s.get_u8(); if not buf.has(id): buf[id] = []
		if buf[id].size() and t - float(buf[id][-1][0]) > GAP: buf[id].clear() # was held back: appears where he is instead of sliding there
		buf[id].append([t, p, y, pt, v, fl, h, cu]); if buf[id].size() > 24: buf[id].pop_front()
func _ammo(me: Pawn, cur: int, mag: int, res: int) -> void:
	var g := me.gun(); if g.is_empty() or me.rel_t > 0.0 or me.since_shot < rtt + 0.25 or me.swap_to >= 0 or me.swap_t > 0.0: mism = 0; return
	if me.cur != cur or int(g.mag) != mag or int(g.res) != res:
		mism += 1
	else: mism = 0
	if mism > 8: mism = 0; if cur < me.guns.size(): var sw := me.cur != cur; me.cur = cur; me.gun().mag = mag; me.gun().res = res; if sw and m.player: m.player.on_event("equip", cur)
func predict(c: Cmd, dt: float) -> void:
	var me := m.me; me.sim(c, dt); hist.append([c, me.global_position, me.vel, me.ads, me.sprinting]); if hist.size() > 120: hist.pop_front()
	if smooth.length() > 0.0001: smooth *= exp(-dt * 12.0)
	# every packet repeats recent commands so a lost one costs nothing
	if c.seq % 2 == 0 or c.b & Cmd.FIRE:
		var n := mini(6, hist.size())
		var s := StreamPeerBuffer.new()
		s.put_u8(CMDS)
		s.put_u8(n)
		s.put_u32((hist[-n][0] as Cmd).seq)
		var age := int(clampf(delay + rtt * 0.5, 0, 0.5) * 1000)
		for i in n: var q: Cmd = hist[hist.size() - n + i][0]; s.put_u16(q.b); s.put_8(roundi(q.mx * 127)); s.put_8(roundi(q.mz * 127)); s.put_16(roundi(wrapf(q.yaw, -PI, PI) / PI * 32767)); s.put_16(roundi(q.pitch / PI * 32767)); s.put_u16(age); s.put_u16(q.b ^ 0x5A5A)
		link.send(1, s.data_array, false)
	_interp()
func _reconcile(me: Pawn, ack: int, f: int, pos: Vector3, vel: Vector3, sl: float) -> void:
	while hist.size() and (hist[0][0] as Cmd).seq < ack: hist.pop_front()
	if not me.alive or not (f & 1): return
	if hist.is_empty() or (hist[0][0] as Cmd).seq != ack:
		if hist.is_empty() and me.global_position.distance_to(pos) > 1.5: me.global_position = pos; me.vel = vel
		return
	var e: float = (hist[0][1] as Vector3).distance_to(pos); if e < 0.035: return
	# rewind to the acknowledged state and replay what the server has not seen yet
	corrections += 1; var was := me.global_position; var keep := [me.ads, me.sprinting, me.last_b, me.sprint_out, me.ev.duplicate(), me.mantle]; me.global_position = pos; me.vel = vel; me.floor_ = bool(f & 4); me.sliding = sl; me.stance = (f >> 9) & 3; me.mantle = 0.0
	for i in range(1, hist.size()): var q: Cmd = hist[i][0]; me.yaw = q.yaw; me.last_b = (hist[i - 1][0] as Cmd).b; me.ads = hist[i][3]; me._move(q, q.b & ~me.last_b, DT); hist[i][1] = me.global_position; hist[i][2] = me.vel
	me.ads = keep[0]; me.last_b = keep[2]; me.sprint_out = keep[3]; me.ev = keep[4]; hist[0][1] = pos; var d := was - me.global_position
	if d.length() < 2.0: smooth += d
	else: smooth = Vector3.ZERO
func _interp() -> void:
	m.time = wall + offs; var rt := m.time - delay
	for id in buf:
		var p: Pawn = m.pawns.get(id); if p == null or p.local or not p.alive: continue
		var h: Array = buf[id]; if h.is_empty(): continue
		p.net_hidden = last_snap - float(h[-1][0]) > GAP and rt > float(h[-1][0]); if p.net_hidden: continue
		var i := h.size() - 1; while i > 0 and h[i][0] > rt: i -= 1
		var a: Array = h[i]; var b: Array = h[mini(i + 1, h.size() - 1)]; var span: float = b[0] - a[0]; var k := clampf((rt - float(a[0])) / span, 0.0, 1.0) if span > 0.001 else 0.0; var pos: Vector3 = (a[1] as Vector3).lerp(b[1], k) if span < 0.4 else (a[1] if k < 0.5 else b[1]); if i == h.size() - 1: pos += (a[4] as Vector3) * clampf(rt - float(a[0]), 0.0, 0.12)
		p.global_position = pos; p.yaw = lerp_angle(a[2], b[2], k); p.pitch = lerpf(a[3], b[3], k); p.vel = (a[4] as Vector3).lerp(b[4], k) if rt - float(h[-1][0]) < 0.2 else Vector3.ZERO; var f: int = a[5]; p.sprinting = bool(f & 2); p.floor_ = bool(f & 4); p.sliding = 0.3 if f & 8 else 0.0; p.ads = 1.0 if f & 16 else 0.0; p.chute = bool(f & 64); p.freefall = bool(f & 128); p.ladder = {"pos": pos, "fwd": p.fwd(), "h": 3.0} if f & 256 else {}; p.stance = (f >> 9) & 3; p.in_vehicle = bool(f & 4096); p.protect = 0.5 if f & 8192 else 0.0; p.eye = lerpf(p.eye, Pawn.EYE[p.stance], 0.2); p.hp = a[6]
		if int(a[7]) != p.cur and int(a[7]) < p.guns.size(): p.cur = a[7]
		if bool(f & 32) and p.rel_t <= 0.0: p.rel_t = 1.8; if m.views.has(p.id): m.views[p.id].on_event("reload", 1.8)
		if not (f & 32): p.rel_t = 0.0
