class_name Match
extends Node3D
## One running game. With `authority` set it owns the truth (offline, listen host or dedicated server); without it, it mirrors a server.
signal event(name: String, a: Array)
signal finished(result: Dictionary)
const NOBODY := -999999
const DETAIL := [0.45, 0.7, 1.0, 1.25] ## how soon the level's meshes simplify with distance, per quality level
var cfg := {}
var authority := true
var dedicated := false
var map: GameMap
var mode: Mode
var pawns := {}
var bots := {}
var me: Pawn
var time := 0.0
var tick := 0
var state := "warmup"        # warmup live end
var state_t := 0.0
var fx: Fx
var views := {}; var bodies: Array[PawnView] = []       # pawn id -> figure. bodies: the fallen whose owner is back already, and faded ones that wait to be used again
var nades := {}
var nade_id := 1
var smokes: Array = []       # [pos, radius, until]
var strikes: Array = []      # [time, pos, owner id]
var gunships: Array = []     # [until, owner id, next shot]
var uav := [0.0, 0.0]        # until, per team
var uav_ffa := {}
var gunship_until := 0.0
var pings := {}              # pawn id -> last time it fired unsuppressed, for the radar
var net: NetSession
var space: PhysicsDirectSpaceState3D
var ladders: Array = []
var player: PlayerCtl
var next_id := 1
var rng := RandomNumberGenerator.new()
var feed: Array = []
var pickups := {}
var pickup_id := 1
var first_blood := false
var _q := PhysicsRayQueryParameters3D.new()
var bot_budget := 0
var spec_id := -1

func setup(c: Dictionary) -> void:
	cfg = c; authority = c.get("authority", true); dedicated = c.get("dedicated", false); rng.randomize()
	map = load("res://maps/%s/%s.scn" % [c.map, c.map]).instantiate(); add_child(map); _q.collide_with_areas = false
	if not dedicated: for n in map.get_node("Static").get_children(): if n is GeometryInstance3D: n.lod_bias = DETAIL[Settings.gfx()]
	for l in map.info.meta.get("ladders", []): ladders.append({"pos": map.v3(l.pos), "fwd": map.v3(l.fwd), "h": l.h, "w": l.w})
	mode = Mode.make(c.mode); mode.tune(c); mode.m = self; add_child(mode)
	if not dedicated: fx = Fx.new(); add_child(fx); fx.setup(self); var ob := ObjectiveFx.new(); add_child(ob); ob.setup(self)
	mode.setup()

func _ready() -> void: space = get_world_3d().direct_space_state

# ------------------------------------------------------------------------------------------- roster
func add_pawn(d: Dictionary) -> Pawn:
	var p := Pawn.new(); p.id = d.get("id", next_id); next_id = maxi(next_id, p.id + 1); p.team = d.team; p.pname = d.name; p.bot = d.get("bot", false); p.local = d.get("local", false); p.op = d.get("op", "vanguard"); p.loadout = d.get("loadout", {}); p.authority = authority; p.name = "P%d" % p.id; add_child(p); pawns[p.id] = p; p.fired.connect(_on_fired); p.global_position = Vector3(0, -50, 0); p.collision_layer = 0
	if p.bot and authority: var b := BotBrain.new(); b.setup(self, p, d.get("diff", "regular")); bots[p.id] = b
	if p.local: me = p
	if p.local and not dedicated: var o: PawnView = PawnView.new(); o.own = true; add_child(o); o.setup(self, p); views[p.id] = o
	if p.local: pass
	elif not dedicated: var v := PawnView.new(); add_child(v); v.setup(self, p); views[p.id] = v
	if net and authority: net.broadcast(["join", _pub(p)])
	return p
## a body stays where it fell until it has faded, even if its owner is back sooner: he gets another figure. Faded ones are used again, so a match makes only a handful
const BODIES := 8
func _lie(v: PawnView) -> void: v.p = null; bodies.append(v)
func _figure(p: Pawn) -> void:
	var v: PawnView = views[p.id]; if v.own or not v.dead or not v.visible: return
	var n: PawnView = null; var i := 0
	while i < bodies.size() and (bodies[i].visible or bodies[i].op != p.op): i += 1
	if i < bodies.size(): n = bodies[i]; bodies.remove_at(i); n.p = p
	elif bodies.size() < BODIES: n = _spare(p)
	else: return
	_lie(v); views[p.id] = n
func _spare(p: Pawn) -> PawnView: var n := PawnView.new(); add_child(n); n.setup(self, p); return n
## one figure of each kind in reserve, made while the match loads instead of in the middle of a fight
func reserve() -> void:
	var have := {}; for v: PawnView in views.values(): if not v.own and not have.has(v.op): have[v.op] = true; _lie(_spare(v.p))
func _pub(p: Pawn) -> Dictionary: return {"id": p.id, "team": p.team, "name": p.pname, "op": p.op, "bot": p.bot, "loadout": p.loadout, "kills": p.kills, "deaths": p.deaths, "score": p.score}
func remove_pawn(id: int) -> void:
	if not pawns.has(id): return
	pawns[id].queue_free(); pawns.erase(id); bots.erase(id)
	if views.has(id):
		var v: PawnView = views[id]; views.erase(id)
		if v.dead and v.visible and not v.own: _lie(v)
		else: v.queue_free()
	if net and authority: net.broadcast(["leave", id])
func enemies(a: Pawn, b: Pawn) -> bool: return a != b and (mode.info.teams == 0 or a.team != b.team)
func team_count(t: int) -> int:
	var n := 0
	for p in pawns.values(): if p.team == t: n += 1
	return n

# ------------------------------------------------------------------------------------------- loop
func _physics_process(dt: float) -> void:
	if map == null: return
	time += dt; tick += 1; state_t += dt
	if net: net.poll(dt)
	if not authority: _client_tick(dt); return
	var frozen := state != "live"
	if me and player:
		var c := player.command(); if frozen: c.b &= Cmd.CROUCH | Cmd.PRONE; c.mx = 0; c.mz = 0
		me.sim(c, dt); player.apply(me.rec_out); _pawn_events(me)
	bot_budget = 3
	for id in bots:
		var b: BotBrain = bots[id]
		if (tick + id) % 2 == 0: b.think(dt * 2.0); if frozen: b.cmd.b = 0; b.cmd.mx = 0; b.cmd.mz = 0
		if (tick + id) % 2 == 0: b.p.sim(b.cmd, dt * 2.0); b.after(); _pawn_events(b.p)
	if net: net.run_remote(dt, frozen)
	_nades(dt); _support()
	for p in pawns.values():
		p.history.append([time, p.global_position, p.yaw, p.stance]); if p.history.size() > 30: p.history.pop_front()
		if p.alive and p.global_position.y < -20.0: kill(p, null, "fall", false)
		if p.alive and p.ladder.is_empty() and p.floor_: _ladder_check(p)
	mode.tick(dt)
	if net and tick % 3 == 0: net.send_snapshots()

func _ladder_check(p: Pawn) -> void:
	for l in ladders:
		var d: Vector3 = p.global_position - l.pos; if absf(d.y) < 0.6 and Vector2(d.x, d.z).length() < 0.75 and p.fwd().dot(l.fwd) > 0.6 and p.vel.dot(l.fwd) > -0.2 and Vector2(p.vel.x, p.vel.z).length() < 1.8 and p.move_noise > 0.02: p.enter_ladder(l)

func _client_tick(dt: float) -> void:
	if me and player and net:
		var c := player.command(); if state != "live": c.b &= Cmd.CROUCH | Cmd.PRONE; c.mx = 0; c.mz = 0
		net.predict(c, dt); player.apply(me.rec_out); _pawn_events(me)
	for id in nades: _nade_step(nades[id], dt)
	mode.client_tick(dt)

## turns simulation events into gameplay (authority) and presentation (everyone)
func _pawn_events(p: Pawn) -> void:
	for e in p.ev:
		match e[0]:
			"throw": if authority: _throw(p, e[1])
			"melee_hit": if authority: _melee(p)
			"fall_dmg": if authority: hurt(p, null, e[1], 1, "fall", p.global_position)
			"stim": if authority: emit_ev("stim", [p.id])
		if p.local and player: player.on_event(e[0], e[1])
		elif views.has(p.id): views[p.id].on_event(e[0], e[1])
	p.ev.clear()

# ------------------------------------------------------------------------------------------- events
func emit_ev(n: String, a: Array, to := 0) -> void:
	## to: 0 everyone, otherwise one pawn id
	if net: net.broadcast(["ev", n, a], to)
	if to == 0 or (me and to == me.id): _on_ev(n, a)
func _on_ev(n: String, a: Array) -> void:
	match n:
		"state": state = a[0]; state_t = 0.0
		"spawn":
			var p: Pawn = pawns.get(a[0]); if p == null: return
			if not authority or p.local: pass
			if not authority: p.spawn(a[1], a[2], a[3], time); p.net_hidden = not p.local # until the server says where he is
			if views.has(p.id): _figure(p); views[p.id].on_spawn()
			if p.local and player: player.on_spawn()
		"kill":
			var v: Pawn = pawns.get(a[0]); var k: Pawn = pawns.get(a[1]); if v == null: return
			if not authority and not v.local and a.size() > 8 and (v.net_hidden or v.global_position.distance_to(a[7]) > 2.5): v.global_position = a[7]; v.yaw = a[8]
			if not authority: v.net_hidden = false; v.alive = false; v.hp = 0.0; v.deaths += 1; v.collision_layer = 0; if k and k != v: k.kills += 1; k.streak += 1
			v.streak = 0; feed.append([time, a]); if feed.size() > 6: feed.pop_front()
			if views.has(v.id): views[v.id].on_death(a[4], a[5], a[2])
			if v.local and player: player.on_death(k, a[2])
		"shot": if not dedicated: _shot_fx(a)
		"nade": if not authority: nades[a[0]] = {"id": a[0], "kind": a[1], "p": a[2], "v": a[3], "owner": a[4], "t": a[5], "rest": false, "stuck": 0}
		"boom":
			nades.erase(a[0]); if a[1] == "smoke": smokes.append([a[2], 5.2, time + 12.0])
			if fx: fx.boom(a[1], a[2]); if player: player.on_boom(a[1], a[2])
		"uav":
			if a[0] < 0: uav_ffa[a[1]] = time + 22.0
			else: uav[a[0]] = time + 22.0
		"gunship": gunship_until = time + a[1]
		"br": if mode is BattleRoyale: mode.on_br(a)
	event.emit(n, a)

# ------------------------------------------------------------------------------------------- shooting
func _on_fired(p: Pawn, shot: int) -> void:
	var s := p.stats(); var o := p.eye_pos(); var d := p.aim_dir(); var sp := deg_to_rad(p.spread()); var r := RandomNumberGenerator.new(); r.seed = p.id * 104729 + shot * 31; var n: int = s.get("pellets", 1); var hits: Array = []; var at := {}; var cone := deg_to_rad(float(s.hip)) if n > 1 else 0.0
	if authority and net and not p.bot and not p.local: at = net.rewind(p)
	var x := d.cross(Vector3.UP).normalized(); var y := x.cross(d)
	for i in n:
		var a := r.randf() * TAU; var q := sqrt(r.randf()) * maxf(sp, cone * (0.72 if p.ads > 0.5 else 1.0)); var dd := (d + (x * cos(a) + y * sin(a)) * tan(q)).normalized(); hits.append_array(_trace(p, o, dd, s, at))
	if not s.sup: pings[p.id] = time
	if authority and mode: mode.on_shot(p)
	if authority:
		var a := [p.id, s.id, hits, o]; if net: net.broadcast(["ev", "shot", a], -p.id)
		_on_ev("shot", a)
	elif p.local: _shot_fx([p.id, s.id, hits])

## walks a bullet through the world. returns [[point, normal, surface, pawn id or 0], ...]
func _trace(p: Pawn, o: Vector3, d: Vector3, s: Dictionary, at: Dictionary) -> Array:
	var out: Array = []; var from := o; var left := 240.0; var trav := 0.0; var power := 1.0; var pen: float = s.pen; var skip := {}
	for step in 4:
		_q.from = from; _q.to = from + d * left; _q.collision_mask = 1 | 2; _q.hit_back_faces = false; var w := space.intersect_ray(_q); var wd := left if w.is_empty() else from.distance_to(w.position); var best := wd; var bp: Pawn = null; var zone := 0
		for v in pawns.values():
			if not v.alive or v.net_hidden or v == p or skip.has(v.id) or not enemies(p, v): continue
			var h: Array = v.ray(from, d, best, at.get(v.id, {})); if not h.is_empty(): best = h[0]; bp = v; zone = h[1]
		if bp:
			var hp := from + d * best; out.append([hp, -d, "flesh", bp.id]); skip[bp.id] = true
			if authority:
				var mul: float = [s.hs, 1.0, 1.0, 0.86][zone]; if s.id in ["longbow", "huntsman"] and zone == 1: mul = 1.12
				p.shots_hit += 1; hurt(bp, p, DB.damage_at(s, trav + best) * mul * power, zone, s.id, o)
			power *= 0.6; from = hp + d * 0.05; trav += best; left -= best; if pen < 0.5: break
			continue
		if w.is_empty(): if out.is_empty(): out.append([from + d * minf(left, 160.0), -d, "", 0])
		if w.is_empty(): break
		var sf: String = w.collider.get_meta("surf", "concrete"); out.append([w.position, w.normal, sf, 0])
		if sf == "glass": from = w.position + d * 0.04; trav += wd; left -= wd; continue
		var soft: float = {"wood": 1.0, "fabric": 1.0, "metal": 0.42, "tile": 0.5, "rubber": 0.8, "concrete": 0.38, "sand": 0.25}.get(sf, 0.0) * pen
		if soft <= 0.02 or power < 0.35: break
		# find the far side of the obstacle
		_q.from = w.position + d * (soft + 0.02); _q.to = w.position + d * 0.005; var e := space.intersect_ray(_q); if e.is_empty(): break
		var thick: float = (e.position as Vector3).distance_to(w.position); if thick > soft: break
		power *= 1.0 - 0.62 * thick / soft; from = e.position + d * 0.02; trav += wd + thick; left -= wd + thick; out.append([e.position, d, sf, 0]); if left < 1.0: break
	return out

func _shot_fx(a: Array) -> void:
	var p: Pawn = pawns.get(a[0]); if p == null or fx == null: return
	var mz: Vector3; if not authority and not p.stats().get("sup", false): pings[p.id] = time
	if p.local and player: mz = player.muzzle()
	elif p.net_hidden and a.size() > 3: mz = a[3]
	elif views.has(p.id): mz = views[p.id].muzzle()
	else: mz = p.eye_pos()
	fx.shot(p, a[1], mz, a[2])
	if player and me and not p.local and enemies(p, me): player.near_miss(mz, a[2])

func _melee(p: Pawn) -> void:
	var o := p.eye_pos(); var d := p.aim_dir(); var best: Pawn = null; var bd := 9.0
	for v in pawns.values():
		if not v.alive or not enemies(p, v): continue
		var to: Vector3 = v.global_position + Vector3(0, v.eye * 0.75, 0) - o; var l := to.length(); if l < DB.MELEE.reach + 0.3 and (l < 0.7 or to.normalized().dot(d) > 0.62) and l < bd and los(o, o + to): best = v; bd = l
	if best: hurt(best, p, DB.MELEE.dmg + 40.0, 1, "blade", o); emit_ev("melee", [p.id, best.id, best.global_position + Vector3(0, 1.1, 0)])
	else:
		_q.from = o; _q.to = o + d * 1.7; _q.collision_mask = 3; var w := space.intersect_ray(_q)
		if not w.is_empty(): emit_ev("melee", [p.id, 0, w.position])

func los(a: Vector3, b: Vector3, smoke := false) -> bool:
	_q.from = a; _q.to = b; _q.collision_mask = 1; if not space.intersect_ray(_q).is_empty(): return false
	if smoke:
		var d := b - a; var l := d.length(); if l < 0.1: return true
		d /= l
		for s in smokes: var t := clampf((s[0] - a).dot(d), 0.0, l); if (a + d * t).distance_squared_to(s[0]) < s[1] * s[1] * 0.8: return false
	return true

# ------------------------------------------------------------------------------------------- damage
func hurt(v: Pawn, by: Pawn, amount: float, zone: int, wid: String, from: Vector3) -> void:
	if not v.alive or state != "live" or v.protect > 0.0 and by != v: return
	if by and by != v and not enemies(by, v): return
	var arm := 0.0
	if zone == 0 and v.helmet > 0.0: var ab := minf(v.helmet, amount * 0.45); v.helmet -= ab; amount -= ab; arm += ab
	elif v.armor > 0.0 and wid != "zone" and wid != "fall": var ab := minf(v.armor, amount * 0.5); v.armor -= ab; amount -= ab; arm += ab
	v.hp -= amount; v.hurt_t = v.clock
	if by and by != v: v.dmg_from[by.id] = v.dmg_from.get(by.id, 0.0) + amount; if zone == 0: by.heads += 1 if v.hp <= 0.0 else 0
	emit_ev("hurt", [v.id, by.id if by else 0, amount, zone, maxf(0.0, v.hp), from, arm], v.id if not v.bot else NOBODY)
	if by and by != v: emit_ev("hit", [v.id, amount, zone, v.hp <= 0.0, arm > 0.5, v.global_position], by.id if not by.bot else NOBODY)
	if bots.has(v.id): bots[v.id].on_hurt(by, from)
	if v.hp <= 0.0: kill(v, by, wid, zone == 0, from)

func kill(v: Pawn, by: Pawn, wid: String, head: bool, from := Vector3.ZERO) -> void:
	if not v.alive: return
	v.alive = false; v.hp = 0.0; v.deaths += 1; v.collision_layer = 0; var dir := (v.global_position - from).normalized() if from != Vector3.ZERO else -v.fwd()
	var as_id := 0; var most := 24.0
	for id in v.dmg_from: if (by == null or id != by.id) and v.dmg_from[id] > most and pawns.has(id): most = v.dmg_from[id]; as_id = id
	if as_id: pawns[as_id].assists += 1; pawns[as_id].score += 50
	if by and by != v:
		by.kills += 1; by.streak += 1; by.score += 100
		if by.has("scavenger"): for g in by.guns: g.res = mini(int(g.st.res), int(g.res) + int(g.st.mag))
		if by.has("quickfix"): by.hurt_t = -99.0; by.hp = minf(100.0, by.hp + 25.0)
		_streak(by)
	emit_ev("kill", [v.id, by.id if by else 0, wid, head, dir, v.vel, as_id, v.global_position, v.yaw])
	if by and by != v and not first_blood: first_blood = true; emit_ev("medal", [by.id, "first"])
	mode.on_kill(v, by, wid)

func _streak(p: Pawn) -> void:
	for k in DB.STREAKS:
		if p.streak == int(DB.STREAKS[k].kills):
			if p.bot: use_streak(p, k, Vector3.ZERO)
			else: p.earned.append(k); emit_ev("streak_ready", [k], p.id)
func use_streak(p: Pawn, k: String, at: Vector3) -> void:
	if not authority: return
	match k:
		"uav": emit_ev("uav", [p.team if mode.info.teams else -1, p.id])
		"strike":
			if at == Vector3.ZERO:
				var best: Pawn = null; for v in pawns.values(): if v.alive and enemies(p, v) and outdoors(v.global_position) and (best == null or rng.randf() < 0.4): best = v
				if best == null: return
				at = best.global_position
			emit_ev("strike", [p.id, at]); for i in 9: strikes.append([time + 2.6 + i * 0.22, at + Vector3(rng.randf_range(-6, 6), 0, rng.randf_range(-6, 6)), p.id])
		"sentry": gunships.append([time + 26.0, p.id, time + 3.0]); emit_ev("gunship", [p.id, 26.0])
func outdoors(p: Vector3) -> bool: _q.from = p + Vector3(0, 1.2, 0); _q.to = p + Vector3(0, 40, 0); _q.collision_mask = 1; return space.intersect_ray(_q).is_empty()

func _support() -> void:
	for i in range(strikes.size() - 1, -1, -1):
		if time >= strikes[i][0]: var s: Array = strikes[i]; strikes.remove_at(i); _q.from = s[1] + Vector3(0, 40, 0); _q.to = s[1] - Vector3(0, 4, 0); _q.collision_mask = 1; var h := space.intersect_ray(_q); var pos: Vector3 = h.position if not h.is_empty() else s[1]; explode("strike", pos + Vector3(0, 0.3, 0), 6.5, 170.0, pawns.get(s[2]), 0)
	for i in range(gunships.size() - 1, -1, -1):
		var g: Array = gunships[i]; var o: Pawn = pawns.get(g[1]); if time > g[0] or o == null: gunships.remove_at(i); continue
		if time < g[2]: continue
		g[2] = time + 0.16; var a := time * 0.35; var from := Vector3(cos(a) * 34, 30, sin(a) * 34); var best: Pawn = null; var bd := 1e9
		for v in pawns.values():
			if v.alive and enemies(o, v) and not v.has("ghost"):
				var d: float = from.distance_to(v.global_position)
				if d < bd and los(from, v.global_position + Vector3(0, 1.3, 0), true): bd = d; best = v
		if best:
			var hit := best.global_position + Vector3(rng.randf_range(-1.3, 1.3), 0.6, rng.randf_range(-1.3, 1.3)); emit_ev("gunshot", [from, hit]); if hit.distance_to(best.global_position + Vector3(0, .6, 0)) < 0.75: hurt(best, o, 24.0, 1, "sentry", from)
		else: g[2] = time + 0.5
	for i in range(smokes.size() - 1, -1, -1): if time > smokes[i][2]: smokes.remove_at(i)

# ------------------------------------------------------------------------------------------- throwables
func _throw(p: Pawn, k: String) -> void:
	var d := p.aim_dir(); var e: Dictionary = DB.EQUIP[k]; var sp := 17.0 if k != "knife" else 34.0; var v := (d + Vector3(0, 0.13 if k != "knife" else 0.03, 0)).normalized() * sp + p.vel * 0.5; var o := p.eye_pos() + d * 0.35 + p.right() * -0.12
	_q.from = p.eye_pos(); _q.to = o; _q.collision_mask = 1; if not space.intersect_ray(_q).is_empty(): o = p.eye_pos()
	var n := {"id": nade_id, "kind": k, "p": o, "v": v, "owner": p.id, "t": float(e.fuse), "rest": false, "stuck": 0}; nade_id += 1; nades[n.id] = n; emit_ev("nade", [n.id, k, o, v, p.id, n.t])

func _nade_step(n: Dictionary, dt: float) -> void:
	if n.stuck and pawns.has(n.stuck) and not pawns[n.stuck].net_hidden: n.p = pawns[n.stuck].global_position + Vector3(0, 1.1, 0)
	if n.rest or n.stuck: return
	var v: Vector3 = n.v; v.y -= (12.5 if n.kind != "knife" else 6.0) * dt; var to: Vector3 = n.p + v * dt; _q.from = n.p; _q.to = to + v.normalized() * 0.05; _q.collision_mask = 1 | 2; var h := space.intersect_ray(_q)
	if h.is_empty(): n.p = to
	else:
		var nn: Vector3 = h.normal; n.p = h.position + nn * 0.05
		if n.kind == "charge_s" or n.kind == "knife":
			n.rest = true
			v = Vector3.ZERO
			if n.kind == "knife": n.t = 12.0; if fx: Sfx.at("hit/metal_%d" % (n.id % 4), n.p, -6.0)
		else:
			var vn := nn * v.dot(nn); v = (v - vn) * 0.72 - vn * 0.36; if fx and v.length() > 1.2: Sfx.at("mech/casing_%d" % (n.id % 4), n.p, 2.0, 0.6)
			if v.length() < 0.9 and nn.y > 0.6: n.rest = true; v = Vector3.ZERO
	n.v = v

func _nades(dt: float) -> void:
	for id in nades.keys():
		var n: Dictionary = nades[id]; var from: Vector3 = n.p; _nade_step(n, dt); n.t -= dt; var o: Pawn = pawns.get(n.owner)
		if n.kind in ["knife", "charge_s"] and not n.rest and not n.stuck and o:
			var d: Vector3 = n.p - from; var l := d.length()
			if l > 0.001:
				for v in pawns.values():
					if v.alive and enemies(o, v):
						var h: Array = v.ray(from, d / l, l + 0.12)
						if not h.is_empty():
							if n.kind == "knife": hurt(v, o, DB.EQUIP.knife.dmg, h[1], "knife", from); emit_ev("melee", [o.id, v.id, n.p]); nades.erase(id); emit_ev("boom", [id, "knife", n.p]); break
							else: n.stuck = v.id; emit_ev("medal", [o.id, "stuck"]); break
				if not nades.has(id): continue
		if n.kind == "knife" and n.rest and o and o.alive and o.lethal == "knife" and o.global_position.distance_to(n.p) < 1.4: o.lethal_n = mini(o.lethal_n + 1, 1); nades.erase(id); emit_ev("boom", [id, "gone", n.p]); continue
		if n.t <= 0.0 and (n.kind != "smoke" or n.rest or n.t < -1.5):
			nades.erase(id); var e: Dictionary = DB.EQUIP[n.kind]
			if n.kind == "knife": emit_ev("boom", [id, "gone", n.p])
			else: explode(n.kind, n.p, e.radius, e.dmg, o, id)

func explode(k: String, pos: Vector3, r: float, dmg: float, by: Pawn, nid: int) -> void:
	emit_ev("boom", [nid, k, pos]); if k == "smoke": return
	for v in pawns.values():
		if not v.alive: continue
		var c: Vector3 = v.global_position + Vector3(0, v.eye * 0.6, 0); var d := pos.distance_to(c); if d > r: continue
		if not los(pos + Vector3(0, 0.12, 0), c) and not los(pos + Vector3(0, 0.5, 0), v.eye_pos()): continue
		if k == "flash":
			if by and by != v and not enemies(by, v): continue
			var look: float = v.aim_dir().dot((pos - v.eye_pos()).normalized()); var pw := clampf(1.15 - d / r, 0.0, 1.0) * lerpf(0.30, 1.0, smoothstep(-0.2, 0.55, look)); v.flash_t = maxf(v.flash_t, pw * 4.2); v.stun = maxf(v.stun, pw * 1.6); if not v.bot: emit_ev("flashed", [pw], v.id)
			if by and by != v and pw > 0.4: by.score += 25
			continue
		if by and by != v and not enemies(by, v): continue
		var a := dmg * pow(1.0 - d / r, 0.75); if v.has("flak"): a *= 0.55
		if by == v: a *= 0.7
		if a > 3.0: hurt(v, by, a, 1, k, pos)
	noise(pos, 60.0, by)

func noise(pos: Vector3, radius: float, by: Pawn) -> void:
	for b in bots.values(): b.hear(pos, radius, by)

# ------------------------------------------------------------------------------------------- spawning
## who appears in front of a wall turns to the nearest direction with a view
func open_yaw(at: Vector3, yaw: float) -> float:
	var o := at + Vector3(0, 1.5, 0); var best := yaw; var bs := -INF
	for i in 17:
		var a := deg_to_rad(15.0) * ceilf(i * 0.5) * (1.0 if i % 2 else -1.0); var d := Vector3.FORWARD.rotated(Vector3.UP, yaw + a); var l := 24.0
		for k in [-0.22, 0.0, 0.22]:
			var h := space.intersect_ray(PhysicsRayQueryParameters3D.create(o, o + d.rotated(Vector3.UP, k) * 24.0, 1)); if not h.is_empty(): l = minf(l, o.distance_to(h.position))
		if i == 0 and l > 9.0: return yaw
		var s := minf(l, 18.0) - absf(a) * 3.5; if s > bs: bs = s; best = yaw + a
	return wrapf(best, -PI, PI)
func respawn(p: Pawn) -> void:
	var s := mode.pick_spawn(p); var lo := p.loadout; if p.bot: lo = bots[p.id].pick_loadout()
	if p.local and player: lo = player.chosen_loadout()
	s.yaw = open_yaw(s.pos, s.yaw); p.spawn(s.pos, s.yaw, lo, time); if bots.has(p.id): bots[p.id].on_spawn()
	emit_ev("spawn", [p.id, s.pos, s.yaw, lo])

func best_spawn(p: Pawn, cands: Array, prefer := Vector3.INF) -> Dictionary:
	var best := {}; var bs := -1e9
	for c in cands:
		var pos := Vector3(c[0], c[1], c[2]); var near := 60.0; var sc := rng.randf_range(0.0, 6.0); var occupied := false
		for q in pawns.values():
			if not q.alive: continue
			var d: float = pos.distance_to(q.global_position); if d < 1.3: occupied = true
			if enemies(p, q):
				near = minf(near, d)
				if d < 45.0 and los(pos + Vector3(0, 1.5, 0), q.eye_pos()): sc -= 22.0
			elif q != p: sc += clampf(14.0 - d, 0.0, 8.0) * 0.35
		if occupied: continue
		sc += minf(near, 34.0) * 1.1; if near < 12.0: sc -= 40.0
		if prefer != Vector3.INF: sc -= pos.distance_to(prefer) * 0.55
		if sc > bs: bs = sc; best = {"pos": pos, "yaw": deg_to_rad(-float(c[3]))}
	if best.is_empty(): var c: Array = cands[rng.randi() % cands.size()]; best = {"pos": Vector3(c[0], c[1], c[2]), "yaw": deg_to_rad(-float(c[3]))}
	return best

func end(result: Dictionary) -> void:
	if state == "end": return
	emit_ev("state", ["end"]); emit_ev("result", [result]); finished.emit(result)
