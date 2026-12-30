class_name BotBrain
extends RefCounted
## Tactical AI. Perceives through sight cones, smoke and sound, reacts with human delays, aims with decaying error and plays the objective.
var m: Match; var p: Pawn; var cmd := Cmd.new(); var d := {}; var diff := "regular"; var rng := RandomNumberGenerator.new()
var target: Pawn; var seen_t := -99.0; var seen_pos := Vector3.ZERO; var visible := false; var react := 0.0; var track_t := 0.0; var err := Vector2.ZERO; var err_to := Vector2.ZERO; var err_t := 0.0; var aim_head := false
var path := PackedVector3Array(); var pi := 0; var repath := 0.0; var goal := Vector3.INF; var goal_t := 0.0; var roam := Vector3.INF
var scan_t := 0.0; var strafe := 1.0; var strafe_t := 0.0; var burst_n := 0; var pause := 0.0; var crouch_t := 0.0; var stuck_t := 0.0; var last_pos := Vector3.ZERO; var jump_t := 0.0; var nade_cd := 6.0; var alert := Vector3.INF; var alert_t := -99.0; var hurt_from := Vector3.INF; var style := 0; var glance := 0.0; var glance_t := 0.0; var use_hold := false; var yaw := 0.0; var pitch := 0.0; var camp_t := 0.0; var loot_goal := Vector3.INF; var idle := false
var lo_cache: Array = []
var esc_t := 0.0; var esc_v := Vector3.ZERO
var hook: Callable          # soak tests drive the pawn themselves

func setup(mm: Match, pp: Pawn, df: String) -> void:
	m = mm; p = pp; diff = df; d = DB.DIFF[df]; rng.seed = p.id * 77 + 13; style = rng.randi() % 3; nade_cd = rng.randf_range(4, 14); lo_cache = [_make_loadout(), _make_loadout()]; p.loadout = lo_cache[0]
func _make_loadout() -> Dictionary:
	var pool := ["raven", "volk", "viper", "raven", "talon", "kestrel", "wasp", "breacher", "rampart", "sentinel", "hornet", "longbow", "bulwark", "hammer", "volk"]; var w: String = pool[rng.randi() % pool.size()]; var att := {}; var c: String = DB.W[w].c
	for a in DB.A: var q: Dictionary = DB.A[a]; if q.slot != "" and c in q.get("for", []) and rng.randf() < 0.22 and not (q.slot == "optic" and DB.W[w].has("optic")) and not a in ["o_scope", "o_marksman", "o_acog"]: att[q.slot] = a
	var camos := DB.CAMO.keys(); return {"op": p.op, "primary": {"id": w, "att": att, "camo": camos[rng.randi() % camos.size()] if rng.randf() < 0.4 else ""}, "secondary": {"id": ["warden", "warden", "stinger", "judge"][rng.randi() % 4], "att": {}, "camo": ""}, "lethal": "frag", "tactical": ["flash", "smoke"][rng.randi() % 2], "perks": ["lightweight" if rng.randf() < 0.5 else "scavenger", "ghost" if rng.randf() < 0.25 else "quickfix", "fasthands"]}
func pick_loadout() -> Dictionary: return lo_cache[rng.randi() % lo_cache.size()]
func on_spawn() -> void: target = null; visible = false; path.clear(); goal = Vector3.INF; roam = Vector3.INF; alert = Vector3.INF; yaw = p.yaw; pitch = 0.0; repath = 0.0; pause = 0.0; hurt_from = Vector3.INF; stuck_t = 0.0; last_pos = p.global_position
func after() -> void: yaw = p.yaw + deg_to_rad(-p.rec_out.x) * 0.35; pitch = p.pitch + deg_to_rad(p.rec_out.y) * 0.35
func hear(pos: Vector3, r: float, by: Pawn) -> void:
	if not p.alive or by == p or (by and not m.enemies(p, by)): return
	var dd := p.global_position.distance_to(pos); if dd < minf(r, d.hear * 2.2) and (alert == Vector3.INF or dd < p.global_position.distance_to(alert) or m.time - alert_t > 3.0): alert = pos + Vector3(rng.randf_range(-3, 3), 0, rng.randf_range(-3, 3)); alert_t = m.time
func on_hurt(by: Pawn, from: Vector3) -> void:
	hurt_from = from; alert = from; alert_t = m.time; if by and target == null: react = minf(react, d.react * 0.6)

func think(dt: float) -> void:
	cmd.b = 0; cmd.mx = 0.0; cmd.mz = 0.0; cmd.seq += 1
	if hook.is_valid(): hook.call(self, dt); return
	if not p.alive or idle: cmd.yaw = p.yaw; cmd.pitch = p.pitch; return
	nade_cd -= dt; pause -= dt; jump_t -= dt; scan_t -= dt
	if scan_t <= 0.0 and m.bot_budget > 0: m.bot_budget -= 1; scan_t = rng.randf_range(0.10, 0.16) if target else rng.randf_range(0.14, 0.24); _scan()
	if p.chute or p.freefall: _drop(); return
	if target and (not target.alive or m.time - seen_t > 3.2): target = null; visible = false
	if target: _fight(dt)
	else: _travel(dt)
	if p.flash_t > 0.8: cmd.b &= ~Cmd.ADS; yaw += rng.randf_range(-1, 1) * dt * 5.0
	cmd.yaw = yaw; cmd.pitch = clampf(pitch, -1.35, 1.35)

func _scan() -> void:
	var o := p.eye_pos(); var f := p.aim_dir(); var best: Pawn = null; var bs := 1e9; var half := deg_to_rad(d.fov * 0.5); var blind: bool = p.flash_t > 0.6; var br: bool = m.mode.id == "br"
	if not blind:
		for q in m.pawns.values():
			if not q.alive or q.net_hidden or not m.enemies(p, q) or q.protect > 0.8: continue
			var c: Vector3 = q.global_position + Vector3(0, q.eye * 0.82, 0); var v := c - o; var l := v.length(); if l > (150.0 if br else 95.0): continue
			var ang := acos(clampf(f.dot(v / maxf(l, 0.01)), -1.0, 1.0)); var known: bool = q == target or (hurt_from != Vector3.INF and hurt_from.distance_to(q.eye_pos()) < 2.5) or l < 3.2 + q.move_noise * 4.0 * (0.35 if q.has("deadsilence") else 1.0)
			if ang > half and not known: continue
			if l > 46.0 and ang > half * 0.55 and not known and q.stance != Pawn.STAND: continue
			var s := l * (1.0 + ang * 0.5) - (9.0 if q == target else 0.0); if s >= bs: continue
			if m.los(o, c, true) or m.los(o, q.global_position + Vector3(0, q.eye, 0), true): bs = s; best = q
	hurt_from = Vector3.INF
	if best:
		if best != target:
			target = best
			track_t = 0.0
			react = d.react * rng.randf_range(0.75, 1.35) * (1.0 + clampf(bs - 30.0, 0.0, 60.0) * 0.008)
			err_to = Vector2(rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * d.err * 1.7
			aim_head = rng.randf() < d.head
			burst_n = 0
			if rng.randf() < 0.12: m.emit_ev("vo_sq", [p.id, "spot"])
		visible = true; seen_t = m.time; seen_pos = best.global_position
	elif target: visible = false

func _aim_at(pt: Vector3, dt: float, k: float) -> float:
	var v := pt - p.eye_pos(); var ty := atan2(-v.x, -v.z); var tp := atan2(v.y, Vector2(v.x, v.z).length()); var dy := wrapf(ty - yaw, -PI, PI); var dp := tp - pitch; var sp: float = 1.0 - exp(-dt * k); var mx := dt * (5.0 + k * 0.9); yaw += clampf(dy * sp, -mx, mx); pitch += clampf(dp * sp, -mx, mx); return Vector2(dy, dp).length()

func _fight(dt: float) -> void:
	track_t += dt; react -= dt; var s := p.stats(); if s.is_empty(): return
	var tp := target.global_position; var dist := p.global_position.distance_to(tp); var far := dist > 34.0
	err_t -= dt; if err_t <= 0.0: err_t = rng.randf_range(0.18, 0.5); var e: float = d.err * lerpf(1.0, 0.34, clampf(track_t / 1.6, 0, 1)) * (1.0 + target.move_noise * 0.55) * (1.45 if p.stun > 0.0 or p.clock - p.hurt_t < 0.4 else 1.0); err_to = Vector2(rng.randfn(0, 0.62), rng.randfn(0, 0.42)) * e
	err = err.lerp(err_to, 1.0 - exp(-dt * 6.0)); var lead := target.vel * clampf(dist / float(s.vel), 0.0, 0.12)
	var pt := (tp + Vector3(0, target.eye * (0.985 if aim_head else 0.74), 0) + lead) if visible else seen_pos + Vector3(0, 1.25, 0); var dir := (pt - p.eye_pos()); var side := dir.cross(Vector3.UP).normalized(); var lt := dir.length(); pt += side * tan(deg_to_rad(err.x)) * lt + Vector3(0, tan(deg_to_rad(err.y)) * lt, 0)
	var off := _aim_at(pt, dt, d.track * (1.35 if track_t < 0.35 else 1.0)); if visible and dist > 7.0 and s.c != "SG" or s.c == "SR": cmd.b |= Cmd.ADS
	var tol := deg_to_rad(1.1 + d.err * 0.5) + atan2(0.32, dist)
	if visible and react <= 0.0 and off < tol and pause <= 0.0 and (p.ads > 0.82 or not (cmd.b & Cmd.ADS)):
		cmd.b |= Cmd.FIRE; burst_n += 1; var lim := 60 if dist < 11.0 else (26 if dist < 26.0 else 12); if s.modes[0] in ["semi", "bolt", "pump"]: lim = 3 if far else 5
		if burst_n > lim: burst_n = 0; pause = rng.randf_range(0.14, 0.42) * (1.4 if far else 1.0)
	if p.gun().mag <= 0 and dist < 14.0 and p.guns.size() > 1 and p.swap_t <= 0.0 and p.cur == 0 and p.guns[1].mag > 0: cmd.b |= Cmd.SWAP if not (p.last_b & Cmd.SWAP) else 0
	if dist < 2.2 and visible and rng.randf() < 0.35 and react <= 0.0: cmd.b |= Cmd.MELEE if not (p.last_b & Cmd.MELEE) else 0
	# grenade at a target that broke line of sight
	if not visible and nade_cd <= 0.0 and dist > 8.0 and dist < 27.0 and m.time - seen_t > 0.7 and p.lethal_n > 0 and rng.randf() < d.nade * 0.25: _lob(seen_pos)
	# movement
	strafe_t -= dt; if strafe_t <= 0.0: strafe_t = rng.randf_range(0.35, 1.15); strafe = [-1.0, 1.0, 0.0][rng.randi() % 3] if dist > 16.0 else [-1.0, 1.0][rng.randi() % 2]
	var want: float = {"SMG": 9.0, "SG": 4.0, "SR": 45.0, "DMR": 32.0, "LMG": 24.0, "AR": 18.0, "PST": 9.0}[s.c]; var mv := Vector3.ZERO; var hold: bool = m.mode.hold(self)
	if visible:
		mv = p.right() * strafe * (0.9 if s.c != "SR" else 0.3)
		if hold: mv += (goal - p.global_position).normalized() * 0.4 if goal != Vector3.INF and p.global_position.distance_to(goal) > 2.0 else Vector3.ZERO
		elif dist > want * 1.35: mv += _path_dir(tp, dt) * 0.8
		elif dist < want * 0.4: mv -= (tp - p.global_position).normalized() * 0.7
		if p.hp < 38.0 and diff != "recruit": mv += (p.global_position - tp).normalized() * 0.8 + p.right() * strafe * 0.5
		crouch_t -= dt; if crouch_t <= 0.0 and dist > 13.0 and rng.randf() < 0.012: crouch_t = rng.randf_range(0.8, 2.0)
	else: mv = _path_dir(seen_pos, dt) * (0.0 if style == 2 and m.time - seen_t < 1.6 else 1.0)
	_steer(mv, dt); var wc := crouch_t > 0.0 and visible; if wc != (p.stance == Pawn.CROUCH) and p.sliding <= 0.0: cmd.b |= Cmd.CROUCH if not (p.last_b & Cmd.CROUCH) else 0

func _travel(dt: float) -> void:
	var s := p.stats(); var gr := p.gun(); goal_t -= dt
	if not gr.is_empty() and gr.mag < s.mag * 0.55 and gr.res > 0 and p.rel_t <= 0.0: cmd.b |= Cmd.RELOAD
	if p.cur != 0 and p.guns.size() > 1 and p.swap_t <= 0.0 and (p.guns[0].mag > 0 or p.guns[0].res > 0): cmd.b |= Cmd.SWAP if not (p.last_b & Cmd.SWAP) else 0
	if p.stance != Pawn.STAND and p.sliding <= 0.0: cmd.b |= (Cmd.CROUCH if p.stance == Pawn.CROUCH else Cmd.PRONE) if not (p.last_b & (Cmd.CROUCH | Cmd.PRONE)) else 0
	if goal_t <= 0.0:
		goal_t = rng.randf_range(1.2, 2.6); var g: Vector3 = m.mode.goal(self)
		if g != Vector3.INF: goal = g
		elif alert != Vector3.INF and m.time - alert_t < 6.0 and rng.randf() < 0.75: goal = alert
		elif roam == Vector3.INF or p.global_position.distance_to(roam) < 2.5 or rng.randf() < 0.05: roam = _roam(); goal = roam
		else: goal = roam
	if m.mode is Mode.SnD: _snd()
	if goal == Vector3.INF: return
	var gd := p.global_position.distance_to(goal); var hold: bool = m.mode.hold(self) and gd < 3.2
	if gd < 1.4 or hold:
		camp_t += dt; _watch(dt); if camp_t > 2.5 and not hold: goal_t = 0.0; roam = Vector3.INF; camp_t = 0.0
		return
	var mv := _path_dir(goal, dt); var look := mv; glance_t -= dt; if glance_t <= 0.0: glance_t = rng.randf_range(0.9, 2.4); glance = rng.randf_range(-0.55, 0.55) if rng.randf() < 0.5 else 0.0
	if alert != Vector3.INF and m.time - alert_t < 2.5 and p.global_position.distance_to(alert) < 30.0: _aim_at(alert + Vector3(0, 1.4, 0), dt, 5.0)
	elif look.length() > 0.1: var a := p.eye_pos() + look.rotated(Vector3.UP, glance) * 8.0; _aim_at(Vector3(a.x, p.eye_pos().y - 0.12 + clampf(_ahead_y() * 0.5, -1.5, 2.0), a.z), dt, 5.5)
	_steer(mv, dt); if mv.length() > 0.5 and gd > 7.0 and p.fwd().dot(mv) > 0.75 and m.time - alert_t > 1.2: cmd.b |= Cmd.SPRINT; if gd > 12.0 and p.sprinting and rng.randf() < 0.0025 * (1.0 if style != 2 else 0.0): cmd.b |= Cmd.CROUCH
func _ahead_y() -> float: return path[mini(pi + 1, path.size() - 1)].y - p.global_position.y if path.size() else 0.0
func _watch(dt: float) -> void:
	glance_t -= dt; if glance_t <= 0.0: glance_t = rng.randf_range(0.8, 2.2); glance = rng.randf_range(-PI, PI) if alert == Vector3.INF or m.time - alert_t > 5.0 else atan2(-(alert.x - p.global_position.x), -(alert.z - p.global_position.z))
	yaw += clampf(wrapf(glance - yaw, -PI, PI) * (1.0 - exp(-dt * 3.0)), -dt * 4.0, dt * 4.0); pitch = lerpf(pitch, 0.0, dt * 3.0); if use_hold: cmd.b |= Cmd.USE
func _snd() -> void:
	var g: Mode.SnD = m.mode; use_hold = false
	if g.phase != "live": return
	if p.id == g.carrier: for s in g.sites: if p.global_position.distance_to(s.p) < s.r - 0.6: use_hold = true; cmd.b |= Cmd.USE; goal = p.global_position
	if p.team != g.attack and not g.bomb.is_empty() and p.global_position.distance_to(g.bomb.p) < 1.6: use_hold = true; cmd.b |= Cmd.USE
func _roam() -> Vector3:
	var rid := m.get_world_3d().navigation_map; var best := Vector3.INF
	for i in 3:
		var q := NavigationServer3D.map_get_random_point(rid, 1, false)
		if q == Vector3.ZERO: continue
		if best == Vector3.INF or absf(q.x) + absf(q.z) < absf(best.x) + absf(best.z) or rng.randf() < 0.3: best = q
	return best
func _path_dir(to: Vector3, dt: float) -> Vector3:
	repath -= dt; esc_t -= dt; var gp := p.global_position
	if esc_t > 0.0:
		if rng.randf() < 0.12: cmd.b |= Cmd.JUMP
		return esc_v
	if repath <= 0.0 or path.is_empty():
		repath = rng.randf_range(0.7, 1.3)
		path = NavigationServer3D.map_get_path(m.get_world_3d().navigation_map, gp, to, true)
		pi = 0
		# the way ends right here but the goal is elsewhere: standing on a roof or pocket without a walkable exit, so jump and climb out
		if path.size() and path[-1].distance_to(to) > 2.5 and Vector2(path[-1].x - gp.x, path[-1].z - gp.z).length() < 1.2: var v0 := to - gp; v0.y = 0.0; esc_v = v0.normalized().rotated(Vector3.UP, rng.randf_range(-1.2, 1.2)); esc_t = rng.randf_range(0.8, 1.9); return esc_v
	while pi < path.size() - 1 and Vector2(path[pi].x - gp.x, path[pi].z - gp.z).length() < 0.55: pi += 1
	if path.is_empty(): return Vector3.ZERO
	var v := path[pi] - gp; v.y = 0.0; return v.normalized() if v.length() > 0.12 else Vector3.ZERO
func _steer(w: Vector3, dt: float) -> void:
	if w.length_squared() < 0.01: stuck_t = 0.0; last_pos = p.global_position; return
	w = w.normalized()
	for q in m.pawns.values(): # gentle separation from teammates
		if q != p and q.alive: var o: Vector3 = p.global_position - q.global_position; var l := o.length(); var sr := 1.9 if q.local or not q.bot else 1.1; if l < sr and l > 0.01: w += Vector3(o.x, 0, o.z) / l * (sr - l) * 0.9
	var c := cos(yaw); var s := sin(yaw); cmd.mx = clampf(w.x * c - w.z * s, -1, 1); cmd.mz = clampf(-w.x * s - w.z * c, -1, 1); stuck_t += dt
	if stuck_t > 0.55:
		if p.global_position.distance_to(last_pos) < 0.32 and jump_t <= 0.0: cmd.b |= Cmd.JUMP; jump_t = 0.8; repath = 0.0; strafe = -strafe; cmd.mx += strafe * 0.7
		stuck_t = 0.0; last_pos = p.global_position
func _lob(at: Vector3) -> void:
	var v := at - p.eye_pos(); var h := Vector2(v.x, v.z).length(); yaw = atan2(-v.x, -v.z); var sp := 17.0; var g := 12.5; var q := pow(sp, 4) - g * (g * h * h + 2.0 * v.y * sp * sp); pitch = atan((sp * sp - sqrt(maxf(0.0, q))) / (g * maxf(h, 1.0))) - 0.12; cmd.b |= Cmd.LETHAL; nade_cd = rng.randf_range(12, 26); m.emit_ev("vo_sq", [p.id, "frag"])
func _drop() -> void:
	if goal == Vector3.INF: goal = m.mode.goal(self)
	var v := goal - p.global_position; v.y = 0; yaw = atan2(-v.x, -v.z); pitch = -0.9 if p.freefall and v.length() < 120.0 else -0.2; cmd.yaw = yaw; cmd.pitch = pitch; cmd.mz = clampf(v.length() / 20.0, 0.0, 1.0)
