class_name Mode
extends Node
## Rules shared by every game type; subclasses override the hooks. Runs fully on the authority, clients only read `pub`.
var m: Match
var id := "tdm"
var info := {}
var score := [0, 0]
var clock := 0.0            # remaining seconds
var pub := {}               # replicated state for HUD
var waiting := {}           # pawn id -> respawn time
var said := {}
static func make(k: String) -> Mode:
	var c: Mode = {"tdm": TDM, "ffa": FFA, "dom": Dom, "hp": Hardpoint, "snd": SnD, "range": Range_, "br": BattleRoyale}.get(k, TDM).new(); c.id = k; c.info = DB.MODES[k].duplicate(); return c
func tune(cfg: Dictionary) -> void:
	for k in ["limit", "time"]: if cfg.has(k) and float(cfg[k]) > 0.0: info[k] = int(cfg[k])
func setup() -> void: clock = info.time
func start() -> void: m.emit_ev("state", ["live"])
func tick(dt: float) -> void:
	if m.state == "warmup":
		if m.state_t > float(m.cfg.get("warmup", 5.0)): start()
	elif m.state == "live":
		clock -= dt; _respawns(); rules(dt)
		if info.time > 0 and clock <= 0.0: time_up()
		_calls()
	if m.tick % 15 == 0: publish()
func client_tick(dt: float) -> void: if m.state == "live": clock = maxf(0.0, clock - dt)
func rules(_dt: float) -> void: pass
func time_up() -> void: finish(0 if score[0] > score[1] else 1 if score[1] > score[0] else -1)
func finish(winner: int) -> void: m.end({"winner": winner, "score": score.duplicate(), "mode": id})
func publish() -> void:
	pub["score"] = score; pub["clock"] = clock; pub["limit"] = info.limit; extra_pub(); if m.net: m.net.broadcast(["mode", pub], 0, false)
	m.event.emit("mode", [pub])
func extra_pub() -> void: pass
func full_state() -> Dictionary: return {}
func sync(_p: Dictionary) -> void:
	clock = _p.get("clock", clock); score = _p.get("score", score)
func request(_p: Pawn, _r: Array) -> void: pass
func on_kill(v: Pawn, _by: Pawn, _w: String) -> void: if info.respawn > 0.0: waiting[v.id] = m.time + info.respawn
func on_shot(p: Pawn) -> void: m.noise(p.global_position, 46.0 if not p.stats().get("sup", false) else 9.0, p)
func _respawns() -> void:
	for pid in waiting.keys():
		if not m.pawns.has(pid): waiting.erase(pid); continue
		if m.time >= waiting[pid]: waiting.erase(pid); m.respawn(m.pawns[pid])
func spawns(k: String) -> Array: return m.map.info.meta.spawns.get(k, [])
func pick_spawn(p: Pawn) -> Dictionary:
	if m.time < 2.0 or m.state == "warmup": return m.best_spawn(p, spawns("a" if p.team == 0 else "b"))
	return m.best_spawn(p, spawns("a") + spawns("b") + spawns("ffa"))
func goal(_b: BotBrain) -> Vector3: return Vector3.INF
func hold(_b: BotBrain) -> bool: return false          # bot should stay near its goal
func on_use(_p: Pawn, _dt: float) -> void: pass
func say(k: String, key := "") -> void:
	if key == "": key = k
	if said.has(key): return
	said[key] = true; m.emit_ev("vo", [k, -1])
func say_team(t: int, ours: String, theirs: String) -> void: m.emit_ev("vo2", [t, ours, theirs])
func _calls() -> void:
	if info.time > 0 and id != "snd":
		if clock < 60.0: say("minute")
		if clock < 30.0: say("thirty")
class TDM extends Mode:
	var lead := -1
	func on_kill(v: Pawn, by: Pawn, w: String) -> void:
		super(v, by, w); if by and by != v and m.state == "live": score[by.team] += 1
		var l := 0 if score[0] > score[1] else 1 if score[1] > score[0] else lead
		if l != lead: if lead >= 0: say_team(l, "lead", "lost_lead")
		lead = l
		for t in 2:
			if score[t] == int(info.limit / 2.0) and not said.has("h%d" % t): said["h%d" % t] = true; say_team(t, "half", "losing")
			if score[t] == info.limit - 5 and not said.has("c%d" % t): said["c%d" % t] = true; say_team(t, "close", "losing")
			if score[t] >= info.limit: finish(t); return
class FFA extends Mode:
	func pick_spawn(p: Pawn) -> Dictionary: return m.best_spawn(p, spawns("ffa") + spawns("a") + spawns("b"))
	func on_kill(v: Pawn, by: Pawn, w: String) -> void:
		super(v, by, w); if by and by.kills >= info.limit: m.end({"winner": by.id, "ffa": true, "mode": id})
	func time_up() -> void:
		var b: Pawn = null; for p in m.pawns.values(): if b == null or p.kills > b.kills: b = p
		m.end({"winner": b.id if b else 0, "ffa": true, "mode": id})
class Range_ extends Mode:
	var coach: RefCounted
	func setup() -> void:
		clock = 0.0; if m.cfg.get("coach", false): coach = load("res://world/coach.gd").new(); coach.setup(m)
	func rules(dt: float) -> void: if coach: coach.tick(dt)
	func draw_top(h: Hud) -> void: if coach: coach.draw(h)
	func pick_spawn(p: Pawn) -> Dictionary: return m.best_spawn(p, spawns("range") if spawns("range").size() else spawns("ffa")) if p.bot else m.best_spawn(p, spawns("range_a") if spawns("range_a").size() else spawns("a"))
	func on_kill(v: Pawn, by: Pawn, w: String) -> void: super(v, by, w)
class Dom extends Mode:
	var flags: Array = []   # name pos radius owner prog(-1..1) 
	var acc := 0.0
	func setup() -> void:
		super(); for f in m.map.info.meta.points.dom: flags.append({"n": f[0], "p": m.map.v3(f[1]), "r": f[2], "own": -1, "prog": 0.0, "cont": false, "in": [0, 0]})
	func rules(dt: float) -> void:
		for f in flags:
			var c := [0, 0]; var who: Array = [[], []]
			for p in m.pawns.values(): if p.alive and p.team < 2 and Vector2(p.global_position.x - f.p.x, p.global_position.z - f.p.z).length() < f.r and absf(p.global_position.y - f.p.y) < 2.4: c[p.team] += 1; who[p.team].append(p)
			f["in"] = c; f.cont = c[0] > 0 and c[1] > 0; if f.cont or c[0] + c[1] == 0:
				if c[0] + c[1] == 0 and f.own >= 0: f.prog = move_toward(f.prog, 1.0 if f.own == 0 else -1.0, dt * 0.2)
				continue
			var t := 0 if c[0] > 0 else 1; var dir := 1.0 if t == 0 else -1.0; var was: float = f.prog; f.prog = clampf(f.prog + dir * dt * (0.16 + 0.06 * mini(c[t], 3)), -1.0, 1.0)
			if f.own == 1 - t and was * f.prog <= 0.0 and was != 0.0: f.own = -1; m.emit_ev("flag", [f.n, -1, t]); say_team(1 - t, "lost_" + String(f.n).to_lower(), "")
			if absf(f.prog) >= 1.0 and f.own != t:
				f.own = t; m.emit_ev("flag", [f.n, t, t]); say_team(t, "cap_" + String(f.n).to_lower(), "")
				for p in who[t]: p.caps += 1; p.score += 150; m.emit_ev("score", ["OBJECTIVE CAPTURED", 150], p.id if not p.bot else Match.NOBODY)
		acc += dt; if acc >= 2.0: acc -= 2.0; for f in flags: if f.own >= 0: score[f.own] += 1
		for t in 2: if score[t] >= info.limit: finish(t); return
	func extra_pub() -> void: pub["flags"] = flags.map(func(f: Dictionary) -> Array: return [f.n, f.p, f.own, snappedf(f.prog, 0.02), f.cont, f.r])
	func pick_spawn(p: Pawn) -> Dictionary:
		if m.time < 2.0 or m.state == "warmup": return super(p)
		var pref := Vector3.INF; for f in flags: if f.own == p.team and f["in"][1 - p.team] == 0: pref = f.p
		return m.best_spawn(p, spawns("a") + spawns("b") + spawns("ffa"), pref)
	func goal(b: BotBrain) -> Vector3:
		var best := Vector3.INF; var bs := 1e9
		for i in flags.size(): var f: Dictionary = flags[i]; var d: float = b.p.global_position.distance_to(f.p) * b.rng.randf_range(0.8, 1.2) + (0.0 if f.own != b.p.team else (45.0 if (b.p.id + i) % 3 else 12.0)) - (18.0 if f.cont else 0.0); if d < bs: bs = d; best = f.p
		return best
	func hold(b: BotBrain) -> bool:
		for f in flags: if b.p.global_position.distance_to(f.p) < f.r and (f.own != b.p.team or f.cont): return true
		return false
class Hardpoint extends Mode:
	var pts: Array = []; var cur := 0; var left := 60.0; var acc := 0.0; var own := -1; var cont := false
	func setup() -> void: super(); for h in m.map.info.meta.points.hp: pts.append({"p": m.map.v3(h[0]), "e": Vector2(h[1][0], h[1][1])})
	func inside(p: Vector3) -> bool: var h: Dictionary = pts[cur]; return absf(p.x - h.p.x) < h.e.x and absf(p.z - h.p.z) < h.e.y and p.y > h.p.y - 1.0 and p.y < h.p.y + 3.4
	func rules(dt: float) -> void:
		left -= dt; if left <= 0.0: left = 60.0; cur = (cur + 1) % pts.size(); own = -1; m.emit_ev("hill", [cur]); m.emit_ev("vo", ["hp_new", -1])
		var c := [0, 0]; for p in m.pawns.values(): if p.alive and p.team < 2 and inside(p.global_position): c[p.team] += 1
		var was := own; var wc := cont; cont = c[0] > 0 and c[1] > 0
		if cont:
			if not wc: m.emit_ev("vo", ["hp_contest", -1])
		elif c[0] + c[1] > 0: own = 0 if c[0] > 0 else 1
		else: own = -1
		if own != was and own >= 0 and not cont: say_team(own, "hp_ours", "hp_enemy")
		acc += dt; if acc >= 1.0:
			acc -= 1.0; if own >= 0 and not cont: score[own] += 1; for p in m.pawns.values(): if p.alive and p.team == own and inside(p.global_position): p.score += 5; p.caps += 1
		for t in 2: if score[t] >= info.limit: finish(t); return
	func extra_pub() -> void: pub["hill"] = [pts[cur].p, own, cont, left, pts[cur].e]
	func goal(b: BotBrain) -> Vector3: var h: Dictionary = pts[cur]; return h.p + Vector3(b.rng.randf_range(-h.e.x, h.e.x) * 0.7, 0, b.rng.randf_range(-h.e.y, h.e.y) * 0.7) if (b.p.id % 4) != 0 or left < 15.0 else h.p + Vector3(b.rng.randf_range(-9, 9), 0, b.rng.randf_range(-9, 9))
	func hold(b: BotBrain) -> bool: return inside(b.p.global_position)
	func pick_spawn(p: Pawn) -> Dictionary: return super(p) if m.time < 2.0 or m.state == "warmup" else m.best_spawn(p, spawns("a") + spawns("b"), pts[cur].p)
class SnD extends Mode:
	var sites: Array = []; var attack := 0; var round_ := 1; var phase := "prep"; var pt := 0.0; var bomb := {}; var carrier := 0; var use := {}; var fuse := 0.0; var drop := Vector3.INF
	func setup() -> void: info.respawn = 0.0; clock = info.time; for s in m.map.info.meta.points.snd: sites.append({"n": s[0], "p": m.map.v3(s[1]), "r": s[2]})
	func start() -> void: super(); _begin()
	func pick_spawn(p: Pawn) -> Dictionary: return m.best_spawn(p, spawns("a" if (p.team == attack) == (m.map.info.meta.get("snd_attack", "a") == "a") else "b"))
	func _begin() -> void:
		phase = "live"; clock = info.time; bomb = {}; use.clear(); drop = Vector3.INF; m.nades.clear(); m.smokes.clear(); for p in m.pawns.values(): m.respawn(p)
		var at: Array = m.pawns.values().filter(func(p: Pawn) -> bool: return p.team == attack); carrier = 0; if at.size(): var hu := at.filter(func(p: Pawn) -> bool: return not p.bot); carrier = (hu[0] if hu.size() and round_ % 2 == 1 else at[m.rng.randi() % at.size()]).id
		m.emit_ev("round", [round_, attack, carrier]); say_team(attack, "snd_a", "snd_d")
	func rules(dt: float) -> void:
		if phase == "over": pt -= dt; clock = maxf(clock, 1.0); if pt <= 0.0: _next()
		if phase == "over": return
		var alive := [0, 0]; for p in m.pawns.values(): if p.alive: alive[p.team] += 1
		var car: Pawn = m.pawns.get(carrier)
		if carrier and (car == null or not car.alive) and bomb.is_empty(): drop = car.global_position if car else sites[0].p; carrier = 0; m.emit_ev("bomb", ["dropped", drop])
		if carrier == 0 and drop != Vector3.INF and bomb.is_empty(): for p in m.pawns.values(): if p.alive and p.team == attack and p.global_position.distance_to(drop) < 1.6: carrier = p.id; drop = Vector3.INF; m.emit_ev("bomb", ["picked", p.id]); break
		# hold USE to plant or defuse
		for p in m.pawns.values():
			var want: bool = p.alive and bool(p.last_b & Cmd.USE) and p.floor_; var k := ""
			if want and p.team == attack and p.id == carrier and bomb.is_empty(): for s in sites: if p.global_position.distance_to(s.p) < s.r: k = "plant:" + s.n
			if want and p.team != attack and not bomb.is_empty() and p.global_position.distance_to(bomb.p) < 1.9: k = "defuse"
			if k == "": use.erase(p.id); continue
			var u: Array = use.get(p.id, [k, 0.0]); if u[0] != k: u = [k, 0.0]
			if u[1] == 0.0: m.emit_ev("vo_sq", [p.id, "plant" if k != "defuse" else "defuse"])
			u[1] += dt; use[p.id] = u; p.vel.x = 0; p.vel.z = 0
			if u[1] >= (4.0 if k != "defuse" else 6.0):
				use.erase(p.id); p.score += 200; p.caps += 1
				if k == "defuse": bomb = {}; m.emit_ev("bomb", ["defused", p.id]); m.emit_ev("vo", ["defused", -1]); _round(1 - attack, "defused"); return
				bomb = {"p": p.global_position, "n": k.substr(6)}; fuse = 40.0; clock = 40.0; carrier = 0; m.emit_ev("bomb", ["planted", p.global_position, bomb.n]); m.emit_ev("vo", ["planted", -1])
		if not bomb.is_empty(): fuse -= dt; clock = fuse; if fuse <= 0.0: m.explode("bomb", bomb.p + Vector3(0, .5, 0), 13.0, 400.0, null, 0); m.emit_ev("vo", ["exploded", -1]); _round(attack, "exploded"); return
		if alive[1 - attack] == 0: _round(attack, "eliminated"); return
		if alive[attack] == 0 and bomb.is_empty(): _round(1 - attack, "eliminated"); return
		if clock <= 0.0 and bomb.is_empty(): _round(1 - attack, "time")
	func time_up() -> void: pass
	func _round(t: int, why: String) -> void: score[t] += 1; phase = "over"; pt = 5.0; m.emit_ev("round_end", [t, why]); say_team(t, "round_win", "round_lose")
	func _next() -> void:
		for t in 2: if score[t] >= info.limit: finish(t); return
		round_ += 1; if round_ % 3 == 1: attack = 1 - attack; m.emit_ev("vo", ["switch", -1])
		_begin()
	func on_kill(v: Pawn, _by: Pawn, _w: String) -> void:
		var left := 0; var last: Pawn = null; for p in m.pawns.values(): if p.alive and p.team == v.team: left += 1; last = p
		if left == 1 and last and not last.bot: m.emit_ev("vo", ["last", -1], last.id)
	func extra_pub() -> void: pub["sites"] = sites.map(func(s: Dictionary) -> Array: return [s.n, s.p, s.r]); pub["bomb"] = bomb; pub["attack"] = attack; pub["round"] = round_; pub["carrier"] = carrier; pub["drop"] = drop; pub["use"] = use
	func goal(b: BotBrain) -> Vector3:
		if not bomb.is_empty(): return bomb.p if b.p.team != attack else bomb.p + Vector3(b.rng.randf_range(-7, 7), 0, b.rng.randf_range(-7, 7))
		if b.p.team == attack: if carrier == 0 and drop != Vector3.INF: return drop
		var s: Dictionary = sites[round_ % 2] if b.p.team == attack else sites[(b.p.id + round_) % 2]; return s.p if b.p.id == carrier else s.p + Vector3(b.rng.randf_range(-6, 6), 0, b.rng.randf_range(-6, 6))
	func hold(b: BotBrain) -> bool: return b.p.team != attack and bomb.is_empty()
