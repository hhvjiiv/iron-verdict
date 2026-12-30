class_name Pawn
extends CharacterBody3D
## Simulated combatant. Runs identically on the server, for bots, and as a predicted copy on the owning client.
signal fired(pawn: Pawn, shot: int)
enum {STAND, CROUCH, PRONE}
const G := 13.5; const STEP := 0.42; const EYE := [1.62, 1.08, 0.40]; const HGT := [1.80, 1.26, 0.80]
const MASK := 1 | 2 | 4 | 8
var id := 0; var team := 0; var pname := ""; var bot := false; var local := false; var op := "vanguard"; var authority := true
var alive := false; var hp := 100.0; var armor := 0.0; var helmet := 0.0; var hurt_t := -99.0; var spawn_t := 0.0; var protect := 0.0
var yaw := 0.0; var pitch := 0.0; var vel := Vector3.ZERO; var stance := STAND; var eye := 1.62; var height := 1.80
var floor_ := true; var floor_n := Vector3.UP; var surf := "concrete"; var air_t := 0.0; var fall_v := 0.0
var sprinting := false; var sliding := 0.0; var slide_dir := Vector3.ZERO; var mantle := 0.0; var mantle_len := 0.4; var m_from := Vector3.ZERO; var m_to := Vector3.ZERO; var ladder := {}; var chute := false; var freefall := false; var in_vehicle := false
var last_b := 0; var clock := 0.0; var speed_mul := 1.0; var move_noise := 0.0
# weapons
var guns: Array[Dictionary] = []; var cur := 0; var ads := 0.0; var bloom := 0.0; var fire_cd := 0.0; var shot_i := 0; var since_shot := 9.0; var burst := 0; var burst_cd := 0.0
var swap_t := 0.0; var swap_to := -1; var rel_t := 0.0; var rel_len := 1.0; var rel_empty := false; var melee_t := 0.0; var throw_t := 0.0; var throw_kind := ""; var cook := 0.0; var heal_t := 0.0; var bolt_t := 0.0; var sprint_out := 0.0; var shots := 0; var melee_done := false
var lethal := "frag"; var lethal_n := 1; var tact := "flash"; var tact_n := 2; var perks: Array = []; var loadout := {}
var rec := Vector2.ZERO; var rec_out := Vector2.ZERO     # recoil still to recover, recoil added this tick (deg)
var flash_t := 0.0; var stun := 0.0
# results for the scoreboard
var kills := 0; var deaths := 0; var assists := 0; var score := 0; var caps := 0; var streak := 0; var dmg_from := {}; var shots_hit := 0; var heads := 0; var ping := 0
var earned: Array = []; var regen := true; var view_t := 0.0; var net_hidden := false     # streaks in hand, lag compensation time, an enemy the server keeps to itself (never set on a server)
var ev: Array = []      # cosmetic events of this tick: [name, data]
var cap: CapsuleShape3D
var history: Array = [] # [time, pos, yaw, stance, pitch] for lag compensation

func _init() -> void:
	cap = CapsuleShape3D.new(); cap.radius = 0.34; cap.height = 1.8; var cs := CollisionShape3D.new(); cs.shape = cap; cs.name = "c"; add_child(cs); cs.position.y = 0.9; collision_layer = 16; collision_mask = MASK

func gun() -> Dictionary: return guns[cur] if cur < guns.size() else {}
func stats() -> Dictionary: return guns[cur].st if cur < guns.size() else {}
func eye_pos() -> Vector3: return global_position + Vector3(0, eye, 0)
func aim_dir() -> Vector3: var cp := cos(pitch); return Vector3(-sin(yaw) * cp, sin(pitch), -cos(yaw) * cp)
func fwd() -> Vector3: return Vector3(-sin(yaw), 0, -cos(yaw))
func right() -> Vector3: return Vector3(cos(yaw), 0, -sin(yaw))
func has(p: String) -> bool: return p in perks
func make_gun(e: Dictionary) -> Dictionary:
	var st := DB.stats(e.id, e.get("att", {})); return {"id": e.id, "att": e.get("att", {}), "camo": e.get("camo", ""), "st": st, "mag": int(st.mag), "res": int(st.res), "mode": 0}

func spawn(pos: Vector3, y: float, lo: Dictionary, now: float) -> void:
	loadout = lo; global_position = pos; yaw = y; pitch = 0.0; vel = Vector3.ZERO; hp = 100.0; armor = 0.0; helmet = 0.0; alive = true; stance = STAND; eye = 1.62; height = 1.8; _shape(); sliding = 0.0; mantle = 0.0; ladder = {}; chute = false; freefall = false; dmg_from.clear(); streak = 0; spawn_t = now; protect = 1.6; flash_t = 0.0; stun = 0.0
	guns.clear(); for k in ["primary", "secondary"]: if lo.has(k) and lo[k].get("id", "") != "": guns.append(make_gun(lo[k]))
	cur = 0; swap_to = -1; swap_t = 0.5; rel_t = 0.0; melee_t = 0.0; throw_t = 0.0; bolt_t = 0.0; ads = 0.0; rec = Vector2.ZERO; fire_cd = 0.0; burst = 0; shot_i = 0; op = lo.get("op", op); perks = lo.get("perks", [])
	lethal = lo.get("lethal", "frag"); lethal_n = DB.EQUIP.get(lethal, {}).get("count", 0); tact = lo.get("tactical", "flash"); tact_n = DB.EQUIP.get(tact, {}).get("count", 0); last_b = 0; history.clear(); collision_layer = 16

func _shape() -> void: cap.height = maxf(height, 0.70); ($c as Node3D).position.y = cap.height * 0.5

# ------------------------------------------------------------------------------------------- tick
func sim(c: Cmd, dt: float) -> void:
	var pr := c.b & ~last_b; last_b = c.b; clock += dt; yaw = c.yaw; pitch = clampf(c.pitch, -1.48, 1.48); rec_out = Vector2.ZERO
	if not alive: return
	protect = maxf(0.0, protect - dt); flash_t = maxf(0.0, flash_t - dt); stun = maxf(0.0, stun - dt)
	if in_vehicle: return
	_move(c, pr, dt); _weapon(c, pr, dt)
	if authority:
		var delay := 3.2 if has("quickfix") else 4.6
		if regen and hp < 100.0 and clock - hurt_t > delay: hp = minf(100.0, hp + dt * (42.0 if has("quickfix") else 30.0))
		if heal_t > 0.0: heal_t -= dt; hp = minf(100.0, hp + dt * 110.0)

func _move(c: Cmd, pr: int, dt: float) -> void:
	if mantle > 0.0:
		mantle -= dt; var u := clampf(1.0 - mantle / mantle_len, 0.0, 1.0); var up := smoothstep(0.0, 0.62, u); var ff := smoothstep(0.42, 1.0, u)
		global_position = Vector3(lerpf(m_from.x, m_to.x, ff), lerpf(m_from.y, m_to.y, up), lerpf(m_from.z, m_to.z, ff)); if mantle <= 0.0: global_position = m_to; vel = fwd() * 2.0; floor_ = true; floor_n = Vector3.UP
		return
	var wish := right() * c.mx + fwd() * c.mz; var wl := minf(1.0, wish.length()); if wl > 0.01: wish = wish.normalized()
	if freefall or chute: _air(c, wish * wl, pr, dt); return
	if not ladder.is_empty(): _on_ladder(c, pr, dt); return
	# stance
	if pr & Cmd.CROUCH:
		if floor_ and (sprinting or Vector2(vel.x, vel.z).length() > 5.0) and sliding <= 0.0 and stance != PRONE: sliding = 0.78 * (1.18 if has("lightweight") else 1.0); slide_dir = Vector3(vel.x, 0, vel.z).normalized(); vel = slide_dir * 8.4; stance = CROUCH; sprinting = false; ev.append(["slide", null])
		elif stance == CROUCH: _try_stance(STAND)
		else: _try_stance(CROUCH)
	if pr & Cmd.PRONE: _try_stance(STAND if stance == PRONE else PRONE)
	if sliding > 0.0: sliding -= dt; if sliding <= 0.0 or not floor_: sliding = 0.0
	var s := stats(); var mv: float = s.get("mv", 1.05) * (1.06 if has("lightweight") else 1.0) * speed_mul
	var want := bool(c.b & Cmd.SPRINT) and c.mz > 0.45 and stance != PRONE and floor_ and ads < 0.3 and rel_t <= 0.0 and melee_t <= 0.0 and since_shot > 0.22 and not (c.b & (Cmd.FIRE | Cmd.ADS)) and stun <= 0.0
	if want and stance == CROUCH and sliding <= 0.0: _try_stance(STAND); want = stance == STAND
	if want and sliding <= 0.0: sprinting = true
	elif sprinting: sprinting = false; sprint_out = 0.16
	sprint_out = maxf(0.0, sprint_out - dt)
	var sp := 4.35 * mv
	if sprinting: sp = 6.35 * mv
	elif stance == CROUCH: sp = 2.45 * mv
	elif stance == PRONE: sp = 1.05 * mv
	sp *= lerpf(1.0, 0.62 if stance == STAND else 0.8, ads); if stun > 0.0: sp *= 0.5
	if c.mz < -0.2: sp *= 0.86
	# jump, mantle
	if pr & Cmd.JUMP or (c.b & Cmd.JUMP and not floor_ and vel.y > -3.0):
		if pr & Cmd.JUMP and stance == PRONE: _try_stance(CROUCH)
		elif _try_mantle(): return
		elif pr & Cmd.JUMP and floor_: 
			if stance == CROUCH and sliding <= 0.0: _try_stance(STAND)
			vel.y = 4.75; floor_ = false; if sliding > 0.0: sliding = 0.0; stance = STAND
			ev.append(["jump", null])
	# horizontal velocity
	var hv := Vector3(vel.x, 0, vel.z); var target := wish * (sp * wl)
	if sliding > 0.0: hv = hv.move_toward(slide_dir * 3.4, dt * 6.6); hv = hv.lerp(hv.length() * (slide_dir * 0.92 + wish * 0.08).normalized(), 0.2)
	elif floor_: hv = hv.move_toward(target, dt * (46.0 if wl > 0.01 else 38.0))
	else: hv = hv.move_toward(target, dt * 9.0)
	vel.x = hv.x; vel.z = hv.z; _slide_ground(dt)
	# view height
	var want_h: float = HGT[stance]; if absf(height - want_h) > 0.001: height = move_toward(height, want_h, dt * (4.2 if want_h > height else 5.2)); _shape()
	eye = move_toward(eye, EYE[stance] - (0.30 if sliding > 0.0 else 0.0), dt * (4.4 if stance != PRONE else 3.6)); move_noise = hv.length() / 6.35

func _try_stance(s: int) -> void:
	if s < stance:
		var need: float = HGT[s]; var h := need - height; if h > 0.02 and test_move(global_transform, Vector3(0, h, 0)): return
	if stance != s: stance = s; ev.append(["stance", s])

func _slide_ground(dt: float) -> void:
	var hv := Vector3(vel.x, 0, vel.z); var m := hv * dt
	if floor_ and floor_n.y > 0.6 and m.length_squared() > 1e-9: m.y = -(floor_n.x * m.x + floor_n.z * m.z) / floor_n.y
	for i in 4:
		if m.length_squared() < 1e-8: break
		var k := move_and_collide(m, false, 0.004); if k == null: break
		var n := k.get_normal(); var rem := k.get_remainder()
		if n.y > 0.62: m = rem.slide(n); continue
		if floor_ and i < 2 and _step(hv, rem): break
		n.y = 0.0; if n.length_squared() < 1e-6: break
		n = n.normalized(); m = rem.slide(n); var v2 := Vector3(vel.x, 0, vel.z).slide(n); vel.x = v2.x; vel.z = v2.z
	# vertical
	if floor_ and vel.y <= 0.0:
		var k := move_and_collide(Vector3(0, -0.30, 0), true, 0.004)
		if k and k.get_normal().y > 0.62: global_position += k.get_travel(); floor_n = k.get_normal(); _surface(k); vel.y = 0.0; air_t = 0.0
		else: floor_ = false; air_t = 0.0; vel.y = 0.0
	if not floor_:
		air_t += dt; vel.y = maxf(vel.y - G * dt, -48.0); fall_v = minf(fall_v, vel.y); var k := move_and_collide(Vector3(0, vel.y * dt, 0), false, 0.004)
		if k:
			var n := k.get_normal()
			if n.y > 0.62: floor_ = true; floor_n = n; _surface(k); _land()
			elif n.y < -0.4: vel.y = minf(vel.y, 0.0)
			else: var r := k.get_remainder().slide(n); move_and_collide(r, false, 0.004); if air_t > 0.6 and absf(vel.y) > 1.0 and absf(k.get_travel().y) < 0.002: floor_ = true; floor_n = Vector3.UP; _land()

func _land() -> void:
	var v := -fall_v; fall_v = 0.0; vel.y = 0.0; ev.append(["land", v])
	if v > 12.5 and authority: ev.append(["fall_dmg", (v - 12.5) * 14.0])

func _surface(k: KinematicCollision3D) -> void:
	var o := k.get_collider(); if o and o.has_meta("surf"): surf = o.get_meta("surf")

func _step(hv: Vector3, rem: Vector3) -> bool:
	var f := Vector3(rem.x, 0, rem.z); if f.length_squared() < 1e-9: f = hv * 0.01
	var probe := f.normalized() * maxf(f.length(), 0.06); var from := global_position; var k := move_and_collide(Vector3(0, STEP, 0), false, 0.004); var up := global_position.y - from.y
	move_and_collide(probe, false, 0.004); k = move_and_collide(Vector3(0, -(up + 0.05), 0), false, 0.004)
	if k and k.get_normal().y > 0.62 and global_position.y > from.y + 0.02: floor_n = k.get_normal(); _surface(k); return true
	global_position = from; return false

func _try_mantle() -> bool:
	if stance == PRONE or mantle > 0.0: return false
	var sp := get_world_3d().direct_space_state; var f := fwd(); var base := global_position; var q := PhysicsRayQueryParameters3D.create(base + Vector3(0, 0.95, 0), base + Vector3(0, 0.95, 0) + f * 0.85, 1 | 2); var h := sp.intersect_ray(q)
	if h.is_empty(): q.from = base + Vector3(0, 0.55, 0); q.to = q.from + f * 0.85; h = sp.intersect_ray(q)
	if h.is_empty() or (h.normal as Vector3).y > 0.4: return false
	var over: Vector3 = Vector3(h.position.x, 0, h.position.z) + f * 0.36; q.from = Vector3(over.x, base.y + 2.35, over.z); q.to = Vector3(over.x, base.y + 0.45, over.z); var d := sp.intersect_ray(q); var thin := false
	if d.is_empty() or (d.normal as Vector3).y < 0.7:
		# nothing to stand on behind the edge: a thin wall, railing or side of a wagon, which is vaulted
		for o in [0.05, 0.14]:
			var e: Vector3 = Vector3(h.position.x, 0, h.position.z) + f * o; q.from = Vector3(e.x, base.y + 2.35, e.z); q.to = Vector3(e.x, base.y + 0.45, e.z); d = sp.intersect_ray(q); if not d.is_empty() and (d.normal as Vector3).y > 0.6: thin = true; break
		if not thin: return false
	var top: float = d.position.y - base.y; if top < 0.5 or top > (2.15 if not thin else 1.75) or (floor_ and top < 0.62): return false
	var to: Vector3 = d.position + Vector3(0, 0.02, 0); if thin: to = Vector3(h.position.x, d.position.y + 0.06, h.position.z) + f * 0.62
	# the landing spot must be empty and nothing, map limits included, may stand between here and there
	if not _fits(to + Vector3(0, 0.03, 0), HGT[CROUCH]): return false
	var t := global_transform; var oldh := height; height = HGT[CROUCH]; _shape(); t.origin = Vector3(base.x, to.y + 0.05, base.z); var blocked := test_move(t, Vector3(to.x - base.x, 0, to.z - base.z)); height = oldh; _shape()
	if blocked: return false
	m_from = base; m_to = to; mantle_len = 0.30 + top * 0.17; mantle = mantle_len; stance = CROUCH if top > 1.0 and not thin else STAND; sprinting = false; sliding = 0.0; vel = Vector3.ZERO; fall_v = 0.0; ev.append(["mantle", mantle_len]); return true

func _fits(at: Vector3, h: float) -> bool:
	var c := CapsuleShape3D.new(); c.radius = 0.31; c.height = h - 0.08; var q := PhysicsShapeQueryParameters3D.new(); q.shape = c; q.transform = Transform3D(Basis(), at + Vector3(0, h * 0.5, 0)); q.collision_mask = MASK; q.exclude = [get_rid()]; return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()
func enter_ladder(l: Dictionary) -> void: ladder = l; vel = Vector3.ZERO; sliding = 0.0; sprinting = false; stance = STAND
func _on_ladder(c: Cmd, pr: int, dt: float) -> void:
	var p: Vector3 = ladder.pos; var f: Vector3 = ladder.fwd; var goal := Vector3(p.x, global_position.y, p.z) - f * 0.42; global_position = global_position.lerp(goal, 1.0 - exp(-dt * 14.0)); var look := clampf(pitch * 1.4 + 0.45, -1.0, 1.0); var v := c.mz * (1.0 if look > -0.2 else -1.0) * 2.9; global_position.y += v * dt; vel = Vector3(0, v, 0); floor_ = false
	if pr & Cmd.JUMP: ladder = {}; vel = -f * 2.6 + Vector3(0, 2.0, 0); return
	if global_position.y > p.y + float(ladder.h) + 0.02: global_position += f * 0.62 + Vector3(0, 0.06, 0); ladder = {}; vel = f * 1.5
	elif global_position.y < p.y + 0.01 and v < 0.0: ladder = {}

func _air(c: Cmd, wish: Vector3, pr: int, dt: float) -> void:
	## parachute drop used by battle royale
	if freefall:
		var dive := clampf(-pitch / 1.2, 0.0, 1.0); var tv := wish * lerpf(16.0, 9.0, dive) + Vector3(0, -lerpf(26.0, 52.0, dive), 0); vel = vel.lerp(tv, 1.0 - exp(-dt * 1.6))
		if pr & Cmd.JUMP or global_position.y < _ground_below() + 62.0: freefall = false; chute = true; ev.append(["chute", null])
	else: vel = vel.lerp(wish * 13.0 + Vector3(0, -5.6 - 3.0 * clampf(-pitch, 0.0, 1.0), 0), 1.0 - exp(-dt * 2.4))
	var k := move_and_collide(vel * dt, false, 0.004)
	if k == null: return
	if k.get_normal().y > 0.5: chute = false; freefall = false; floor_ = true; vel = Vector3.ZERO; fall_v = 0.0; ev.append(["land", 5.0])
	else: move_and_collide(k.get_remainder().slide(k.get_normal()), false, 0.004)
func _ground_below() -> float:
	var q := PhysicsRayQueryParameters3D.create(global_position, global_position - Vector3(0, 900, 0), 1); var h := get_world_3d().direct_space_state.intersect_ray(q); return h.position.y if not h.is_empty() else 0.0

# ------------------------------------------------------------------------------------------- weapons
func can_shoot() -> bool: return alive and swap_t <= 0.0 and melee_t <= 0.0 and throw_t <= 0.0 and mantle <= 0.0 and ladder.is_empty() and sprint_out <= 0.0 and not sprinting and bolt_t <= 0.0 and not chute and not freefall
func spread() -> float:
	var s := stats(); if s.is_empty(): return 1.0
	var hip: float = s.hip; hip *= 0.78 if stance == CROUCH else (0.62 if stance == PRONE else 1.0); hip *= 1.0 + 0.55 * clampf(Vector2(vel.x, vel.z).length() / 4.4, 0.0, 1.3); if not floor_: hip *= 2.0
	var a: float = s.adsp * (1.0 + 0.5 * clampf(Vector2(vel.x, vel.z).length() / 3.0, 0.0, 1.0)); if not floor_: a += 1.2
	return lerpf(hip + bloom, a + bloom * 0.12, smoothstep(0.0, 1.0, ads))

func _weapon(c: Cmd, pr: int, dt: float) -> void:
	since_shot += dt; fire_cd = maxf(-0.02, fire_cd - dt); swap_t = maxf(0.0, swap_t - dt); bolt_t = maxf(0.0, bolt_t - dt); bloom = maxf(0.0, bloom - dt * 9.0); burst_cd = maxf(0.0, burst_cd - dt); if since_shot > 0.32: shot_i = 0
	var g := gun(); var s := stats()
	# recoil recovery is reported back to whoever owns the aim
	if since_shot > 0.09 and rec.length_squared() > 1e-6: var rc: float = s.get("rc", 6.0); var back := rec * (1.0 - exp(-dt * rc)); rec -= back; rec_out -= back
	# melee
	if melee_t > 0.0:
		melee_t -= dt; if not melee_done and melee_t < DB.MELEE.time - DB.MELEE.hit: melee_done = true; ev.append(["melee_hit", null])
	if throw_t > 0.0:
		throw_t -= dt
		if throw_kind != "" and throw_t < 0.30: ev.append(["throw", throw_kind]); throw_kind = ""
	if swap_to >= 0 and swap_t <= 0.0: cur = swap_to; swap_to = -1; swap_t = 0.34 * (0.7 if has("fasthands") else 1.0); ads = 0.0; ev.append(["equip", cur]); return
	if pr & Cmd.MELEE and melee_t <= 0.0 and throw_t <= 0.0 and mantle <= 0.0: melee_t = DB.MELEE.time; melee_done = false; rel_t = 0.0; ev.append(["melee", null])
	if g.is_empty(): return
	if pr & Cmd.SWAP and guns.size() > 1 and swap_to < 0: swap_to = (cur + 1) % guns.size(); swap_t = 0.20; rel_t = 0.0; burst = 0; ev.append(["holster", null])
	if pr & Cmd.MODE and (s.modes as Array).size() > 1: g.mode = (int(g.mode) + 1) % (s.modes as Array).size(); ev.append(["mode", s.modes[g.mode]])
	if throw_t <= 0.0 and melee_t <= 0.0 and swap_t <= 0.0:
		var tk := ""
		if pr & Cmd.LETHAL and lethal_n > 0: tk = lethal
		elif pr & Cmd.TACT and tact_n > 0: tk = tact
		if tk != "":
			rel_t = 0.0
			if tk == "stim": throw_t = 0.9; tact_n -= 1; heal_t = 0.9; ev.append(["stim", null])
			else: throw_t = 0.62 * (0.8 if has("fasthands") else 1.0); throw_kind = tk; ev.append(["windup", tk]); if tk == lethal: lethal_n -= 1
			if tk == tact and tk != "stim": tact_n -= 1
	# aiming
	var wa := bool(c.b & Cmd.ADS) and not sprinting and melee_t <= 0.0 and throw_t <= 0.0 and swap_t <= 0.12 and mantle <= 0.0 and not chute and not freefall and ladder.is_empty()
	if rel_t > 0.0 and s.anim != "pump": wa = false
	ads = move_toward(ads, 1.0 if wa else 0.0, dt / float(s.ads) if wa else dt / (float(s.ads) * 0.75))
	# reload
	if rel_t > 0.0:
		rel_t -= dt
		if s.anim == "pump":
			if c.b & Cmd.FIRE and g.mag > 0 and pr & Cmd.FIRE: rel_t = 0.0; ev.append(["reload_stop", null]); bolt_t = 0.12
			elif rel_t <= 0.0:
				g.mag += 1; g.res -= 1
				if g.mag < s.mag and g.res > 0: rel_t = s.rl * _rl_mul(); rel_len = rel_t; ev.append(["shell", rel_t])
				else: ev.append(["reload_stop", null]); if rel_empty: bolt_t = 0.4; ev.append(["pump", 0.45])
		elif rel_t <= 0.0: var n := mini(int(s.mag) + (1 if not rel_empty and s.anim != "belt" else 0) - int(g.mag), int(g.res)); g.mag += n; g.res -= n; ev.append(["reload_done", null])
		if rel_t > 0.0 and s.anim != "pump": return
	elif (pr & Cmd.RELOAD or (g.mag <= 0 and since_shot > 0.22)) and g.mag < s.mag and g.res > 0 and swap_t <= 0.0 and melee_t <= 0.0 and throw_t <= 0.0 and bolt_t <= 0.0:
		rel_empty = g.mag <= 0; rel_len = (s.rle if rel_empty else s.rl) * _rl_mul(); rel_t = rel_len; burst = 0; ev.append(["shell" if s.anim == "pump" else "reload", rel_len]); return
	# fire
	var mode: String = s.modes[g.mode]; var held := bool(c.b & Cmd.FIRE); if held: sprinting = false
	if burst > 0 and fire_cd <= 0.0 and can_shoot():
		_shoot(g, s)
		burst -= 1
		if burst == 0: burst_cd = s.get("burst_gap", 0.15)
	elif held and burst == 0 and burst_cd <= 0.0 and fire_cd <= 0.0 and can_shoot():
		if g.mag <= 0:
			if pr & Cmd.FIRE: ev.append(["dry", null])
		elif mode == "burst": burst = int(s.get("burst", 3)) - 1; _shoot(g, s)
		else: _shoot(g, s)

func _rl_mul() -> float: return 0.82 if has("fasthands") and false else 1.0
func _shoot(g: Dictionary, s: Dictionary) -> void:
	if g.mag <= 0: burst = 0; return
	g.mag -= 1; fire_cd += 60.0 / float(s.rpm); if fire_cd < 0.0: fire_cd = 60.0 / float(s.rpm)
	since_shot = 0.0; shots += 1; protect = 0.0; var pat: Array = s.pat; var h: float = pat[shot_i % pat.size()]; var st := 0.86 if stance == CROUCH else (0.62 if stance == PRONE else 1.0); var first := 0.72 if shot_i == 0 else 1.0; var r := RandomNumberGenerator.new(); r.seed = id * 7919 + shots
	var k := Vector2((h * 0.9 + r.randf_range(-0.35, 0.35)) * float(s.rh), float(s.rv) * r.randf_range(0.88, 1.12) * first) * st * lerpf(1.18, 1.0, ads); rec += k * Vector2(0.55, 0.60); rec_out += k; shot_i += 1; bloom = minf(bloom + 0.42 + float(s.rv) * 0.22, 3.2)
	if s.modes[0] == "bolt" and g.mag >= 0: bolt_t = 60.0 / float(s.rpm) * 0.82; ev.append(["bolt", 60.0 / float(s.rpm) * 0.86])
	elif s.modes[0] == "pump": ev.append(["pump", 60.0 / float(s.rpm) * 0.86])
	fired.emit(self, shots)

func hit_shapes(p: Vector3, y: float, stc: int, pit: float, spd := 0.0) -> Array:
	## analytic hitboxes: [a, b, radius, zone]. zones: 0 head 1 chest 2 belly 3 limb
	var b := Basis(Vector3.UP, y); var o: Array
	if stc == PRONE: o = [[Vector3(0, .30, -.42), Vector3(0, .33, -.50), .135, 0], [Vector3(0, .24, -.05), Vector3(0, .22, -.30), .21, 1], [Vector3(0, .20, .30), Vector3(0, .20, .05), .20, 2], [Vector3(-.13, .13, 1.05), Vector3(-.10, .16, .35), .11, 3], [Vector3(.13, .13, 1.05), Vector3(.10, .16, .35), .11, 3]]
	else:
		var h := eye if stc != PRONE else 0.4; var lean := -.06 if spd < 5.0 else -.26; var dy := h - 1.62; var hy := 1.665 + dy; o = [[Vector3(0, hy - .02, lean - .06), Vector3(0, hy + .06, lean - .05), .125, 0], [Vector3(0, hy - .24, lean * .9), Vector3(0, hy - .42, lean * .5), .205, 1], [Vector3(0, hy - .52, lean * .3), Vector3(0, maxf(.42, hy - .74), 0), .185, 2], [Vector3(-.12, .10, .02), Vector3(-.10, maxf(.5, hy - .78), 0), .115, 3], [Vector3(.12, .10, .02), Vector3(.10, maxf(.5, hy - .78), 0), .115, 3], [Vector3(.24, hy - .30, lean), Vector3(.18, hy - .46, lean - .26), .075, 3], [Vector3(-.24, hy - .30, lean), Vector3(-.10, hy - .44, lean - .36), .075, 3]]
	for q in o: q[0] = p + b * (q[0] as Vector3); q[1] = p + b * (q[1] as Vector3)
	return o

static func ray_capsule(ro: Vector3, rd: Vector3, a: Vector3, b: Vector3, r: float) -> float:
	var ba := b - a; var oa := ro - a; var baba := ba.dot(ba); var bard := ba.dot(rd); var baoa := ba.dot(oa); var rdoa := rd.dot(oa); var oaoa := oa.dot(oa); var A := baba - bard * bard; var B := baba * rdoa - baoa * bard; var C := baba * oaoa - baoa * baoa - r * r * baba; var h := B * B - A * C
	if h >= 0.0 and A > 1e-9:
		var t := (-B - sqrt(h)) / A; var y := baoa + t * bard
		if y > 0.0 and y < baba: return t
		var oc := oa if y <= 0.0 else ro - b; B = rd.dot(oc); C = oc.dot(oc) - r * r; h = B * B - C; if h > 0.0: return -B - sqrt(h)
	elif A <= 1e-9: B = rd.dot(oa); C = oa.dot(oa) - r * r; h = B * B - C; if h > 0.0: return -B - sqrt(h)
	return -1.0

func ray(ro: Vector3, rd: Vector3, maxd: float, at := {}) -> Array:
	## closest hit on this pawn: [distance, zone] or empty. `at` overrides the pose for lag compensation
	var p: Vector3 = at.get("p", global_position); var c := p + Vector3(0, 0.9 if stance != PRONE else 0.3, 0) - ro; var t := c.dot(rd); if t < -1.2 or t > maxd + 1.2 or (c - rd * t).length_squared() > 1.9: return []
	var best := maxd; var zone := -1
	for q in hit_shapes(p, at.get("y", yaw), at.get("s", stance), 0.0, Vector2(vel.x, vel.z).length()):
		var d := ray_capsule(ro, rd, q[0], q[1], q[2]); if d > 0.0 and d < best: best = d; zone = q[3]
	return [best, zone] if zone >= 0 else []
