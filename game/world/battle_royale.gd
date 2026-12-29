class_name BattleRoyale
extends Mode
## Drop from the transport, scavenge, stay ahead of the storm, be the last one alive.
const STAGES := [[75.0, 60.0, 0.56, 1.0], [55.0, 45.0, 0.50, 2.0], [45.0, 38.0, 0.48, 4.0], [32.0, 30.0, 0.45, 7.0], [24.0, 24.0, 0.40, 10.0], [16.0, 20.0, 0.0, 14.0]]   # wait, shrink, factor, damage per second
const TIER := [Color(0.72, 0.74, 0.76), Color(0.26, 0.62, 1.0), Color(0.72, 0.36, 1.0), Color(1.0, 0.72, 0.18)]
const ARMOR := [50.0, 100.0, 150.0]; const HELM := [40.0, 70.0, 100.0]
var phase := "plane"; var plane := {}; var zone := {}; var loot := {}; var lid := 1; var kits := {}; var use := {}; var nodes := {}; var near_t := 0.0; var place := {}; var total := 0; var plane_node: Node3D; var wall_node: MeshInstance3D; var dmg_t := 0.0; var drops: Array = []; var crates: Array = []; var bot_land := {}; var spots: Array = []; var alive_n := 0; var ended := false; var hint: Dictionary = {}
func setup() -> void:
	info.respawn = 0.0; info.time = 0; clock = 0.0; var B: Array = m.map.info.bounds; var c := Vector2((B[0][0] + B[1][0]) * 0.5, (B[0][2] + B[1][2]) * 0.5); var R := maxf(B[1][0] - B[0][0], B[1][2] - B[0][2]) * 0.5; zone = {"c": c, "r": R * 1.25, "nc": c, "nr": R * 1.25, "sc": c, "sr": R * 1.25, "st": -1, "t": 40.0, "go": false}; var a := m.rng.randf() * TAU; var o := Vector2(cos(a), sin(a)) * R * 0.35; var d := Vector2(cos(a + 1.9), sin(a + 1.9)); var L := R * 1.35; var alt := clampf(R * 0.55, 60.0, 230.0); plane = {"a": Vector3(c.x + o.x - d.x * L, alt, c.y + o.y - d.y * L), "b": Vector3(c.x + o.x + d.x * L, alt, c.y + o.y + d.y * L), "t": -1.0, "dur": maxf(12.0, L * 2.0 / 62.0)}
	if m.authority: _scatter()
	if not m.dedicated: _visuals()
func full_state() -> Dictionary: return {"loot": loot, "plane": plane, "phase": phase, "zone": zone}
func start() -> void:
	super(); total = m.pawns.size(); alive_n = total; phase = "plane"; plane.t = m.time; m.emit_ev("br", ["plane", plane.a, plane.b, plane.t, plane.dur, total])
	for p in m.pawns.values(): p.regen = false; _board(p)
	m.emit_ev("zone", ["DROP IN", "JUMP WHEN READY"])
func _board(p: Pawn) -> void:
	var lo := p.loadout.duplicate(true); lo.erase("primary"); lo["secondary"] = {"id": "warden", "att": {}, "camo": ""}; lo["lethal"] = "frag"; lo["tactical"] = "smoke"; p.spawn(plane.a, _plane_yaw(), lo, m.time); p.lethal_n = 0; p.tact_n = 0; p.in_vehicle = true; p.regen = false; kits[p.id] = 1; if m.bots.has(p.id): m.bots[p.id].on_spawn(); bot_land[p.id] = _land_spot(p)
	m.emit_ev("spawn", [p.id, plane.a, _plane_yaw(), lo])
func _plane_yaw() -> float: var d: Vector3 = plane.b - plane.a; return atan2(-d.x, -d.z)
func plane_pos() -> Vector3: return (plane.a as Vector3).lerp(plane.b, clampf((m.time - float(plane.t)) / float(plane.dur), 0.0, 1.0)) if plane.t >= 0.0 else plane.a
func _land_spot(p: Pawn) -> Vector3:
	var best := Vector3.ZERO; var bs := -1.0
	for i in 5: var q: Vector3 = spots[m.rng.randi() % spots.size()] if spots.size() else Vector3.ZERO; var d := _seg_d(q); var s := m.rng.randf() * 60.0 - d * 0.25; if best == Vector3.ZERO or s > bs: bs = s; best = q
	return best
func _seg_d(q: Vector3) -> float: var a := Vector2(plane.a.x, plane.a.z); var b := Vector2(plane.b.x, plane.b.z); var p := Vector2(q.x, q.z); var ab := b - a; return p.distance_to(a + ab * clampf((p - a).dot(ab) / ab.length_squared(), 0, 1))
# ---- loot -------------------------------------------------------------------------------------
func _scatter() -> void:
	var L: Array = m.map.info.meta.get("loot", []); for l in L: spots.append(m.map.v3(l))
	if spots.is_empty(): var rid := m.get_world_3d().navigation_map; for i in 90: var q := NavigationServer3D.map_get_random_point(rid, 1, false); if q != Vector3.ZERO: spots.append(q)
	if spots.is_empty(): for k in ["a", "b", "ffa"]: for s in spawns(k): spots.append(Vector3(s[0], s[1], s[2]))
	for s in spots: _roll(s)
func _roll(s: Vector3) -> void:
	var r := m.rng; var t := _tier(); _put("wpn", s, t); if r.randf() < 0.85: _put("ammo", s + _jit(1.1), 0)
	if r.randf() < 0.48: _put("armor", s + _jit(1.4), mini(2, _tier()))
	if r.randf() < 0.34: _put("helm", s + _jit(1.4), mini(2, _tier()))
	if r.randf() < 0.50: _put("heal", s + _jit(1.3), 0)
	if r.randf() < 0.36: _put(["frag", "flash", "smoke", "charge_s"][r.randi() % 4], s + _jit(1.3), 0)
func _tier(boost := 0.0) -> int: var x := m.rng.randf() - boost; return 3 if x < 0.05 else (2 if x < 0.18 else (1 if x < 0.48 else 0))
func _jit(r: float) -> Vector3: var a := m.rng.randf() * TAU; return Vector3(cos(a), 0.0, sin(a)) * r
func _put(k: String, at: Vector3, t: int, w := {}) -> void:
	var o := {"id": lid, "k": k, "p": at, "t": t}; lid += 1
	if k == "wpn": o["w"] = w if w.size() else _roll_gun(t)
	loot[o.id] = o; if m.state == "live": m.emit_ev("br", ["loot", o])
func _roll_gun(t: int) -> Dictionary:
	var pool := ["raven", "volk", "viper", "wasp", "breacher", "raven", "viper"] if t == 0 else (["volk", "talon", "hornet", "sentinel", "kestrel", "breacher", "rampart"] if t == 1 else (["talon", "kestrel", "sentinel", "longbow", "bulwark", "hammer", "volk"] if t == 2 else ["longbow", "strelok", "hammer", "bulwark", "talon", "kestrel"])); var id: String = pool[m.rng.randi() % pool.size()]; var att := {}; var c: String = DB.W[id].c; var ks := DB.A.keys(); ks.shuffle(); var want: int = [0, 2, 3, 5][t]
	for a in ks:
		if att.size() >= want: break
		var q: Dictionary = DB.A[a]; if q.slot != "" and not att.has(q.slot) and c in q.get("for", []) and not (q.slot == "optic" and DB.W[id].has("optic")): att[q.slot] = a
	return {"id": id, "att": att, "camo": "gold" if t == 3 else ""}
func _take(p: Pawn, o: Dictionary, swap := false) -> bool:
	var k: String = o.k; var msg := ""
	match k:
		"wpn":
			if p.guns.size() >= 2 and not swap and not (p.guns.size() == 2 and p.guns[1].id == "warden" and p.guns[1].st.c == "PST" and o.w.id != "warden"): return false
			var g := p.make_gun(o.w); g.res = int(g.st.mag) * 2; g["tier"] = o.t
			if p.guns.size() < 2: p.guns.push_front(g); p.cur = 0
			else:
				var i := 1 if not swap and p.guns[1].id == "warden" else p.cur
				var old: Dictionary = p.guns[i]
				if old.id != "warden": _put("wpn", p.global_position + p.right() * 0.5, old.get("tier", 0), {"id": old.id, "att": old.att, "camo": old.camo})
				p.guns[i] = g; p.cur = i
			p.swap_t = 0.45; p.rel_t = 0.0; p.swap_to = -1; msg = DB.W[o.w.id].n; m.emit_ev("br", ["guns", p.id, p.guns.map(func(x: Dictionary) -> Dictionary: return {"id": x.id, "att": x.att, "camo": x.camo, "mag": x.mag, "res": x.res, "tier": x.get("tier", 0)}), p.cur])
		"ammo":
			if p.guns.is_empty(): return false
			var need := false; for g in p.guns: if int(g.res) < int(g.st.res): need = true; g.res = mini(int(g.st.res), int(g.res) + int(g.st.mag) * 2)
			if not need: return false
			msg = "AMMUNITION"
		"armor":
			if p.armor >= ARMOR[o.t] - 1.0: return false
			p.armor = ARMOR[o.t]; msg = "ARMOR VEST LV %d" % (o.t + 1)
		"helm":
			if p.helmet >= HELM[o.t] - 1.0: return false
			p.helmet = HELM[o.t]; msg = "HELMET LV %d" % (o.t + 1)
		"heal":
			if int(kits.get(p.id, 0)) >= 5: return false
			kits[p.id] = int(kits.get(p.id, 0)) + 1; msg = "MED KIT"
		"frag", "charge_s":
			if p.lethal_n >= 3: return false
			if p.lethal != k: p.lethal = k; p.lethal_n = 0
			p.lethal_n += 1; msg = DB.EQUIP[k].n.to_upper()
		"flash", "smoke":
			if p.tact_n >= 3: return false
			if p.tact != k: p.tact = k; p.tact_n = 0
			p.tact_n += 1; msg = DB.EQUIP[k].n.to_upper()
	loot.erase(o.id); m.emit_ev("br", ["gone", o.id]); if not p.bot: m.emit_ev("pickup", [p.id, msg], p.id)
	return true
func near_loot(p: Pawn, r := 1.5, only := "") -> Array:
	var o: Array = []; var g := p.global_position; for l in loot.values(): if absf(l.p.x - g.x) < r and absf(l.p.z - g.z) < r and absf(l.p.y - g.y) < 1.7 and (only == "" or l.k == only): o.append(l)
	return o
func prompt(p: Pawn) -> String:
	if phase == "plane" and p.in_vehicle: return ""
	var w := near_loot(p, 1.6, "wpn"); if w.size(): return "TAKE  " + DB.W[w[0].w.id].n
	return ""
# ---- authority --------------------------------------------------------------------------------
func tick(dt: float) -> void:
	super(dt); if m.state != "live": return
	for p in m.pawns.values(): if p.in_vehicle and phase == "plane": p.global_position = plane_pos()
	if not m.dedicated: _draw_world(dt)
func rules(dt: float) -> void:
	if phase == "plane":
		var u := (m.time - float(plane.t)) / float(plane.dur); var left := 0
		for p in m.pawns.values():
			if not p.alive or not p.in_vehicle: continue
			left += 1; var j: bool = bool(p.last_b & Cmd.JUMP) and u > 0.06; if p.bot: var t: Vector3 = bot_land.get(p.id, Vector3.ZERO); var pp := plane_pos(); var nd := Vector2(t.x - pp.x, t.z - pp.z).dot(Vector2(plane.b.x - plane.a.x, plane.b.z - plane.a.z).normalized()); j = nd < 95.0 and u > 0.08
			if j or u > 0.94: _jump(p)
		if left == 0: phase = "play"
	_zone(dt)
	for p in m.pawns.values():
		if not p.alive or p.in_vehicle or p.freefall or p.chute: continue
		if (m.tick + p.id) % (6 if not p.bot else 14) == 0:
			for l in near_loot(p): if _take(p, l): break
		if p.last_b & Cmd.USE and not p.bot:
			if not use.has(p.id): use[p.id] = true; var w := near_loot(p, 1.6, "wpn"); if w.size(): _take(p, w[0], true)
		else: use.erase(p.id)
		if p.bot and p.hp < 55.0 and p.clock - p.hurt_t > 3.0 and int(kits.get(p.id, 0)) > 0: _heal(p)
	for i in range(drops.size() - 1, -1, -1):
		var d: Dictionary = drops[i]
		d.p.y -= 9.0 * dt
		if d.p.y <= d.g: drops.remove_at(i); var at := Vector3(d.p.x, d.g, d.p.z); for j in 3: _put("wpn", at + _jit(1.0), 2 + (m.rng.randi() % 2))
		if d.p.y <= d.g: var a2 := Vector3(d.p.x, d.g, d.p.z); _put("armor", a2 + _jit(1.3), 2); _put("helm", a2 + _jit(1.3), 2); _put("ammo", a2 + _jit(1.2), 0); m.emit_ev("br", ["landed", a2])
func _jump(p: Pawn) -> void: p.in_vehicle = false; p.freefall = true; p.floor_ = false; p.vel = (plane.b - plane.a).normalized() * 40.0; m.emit_ev("br", ["jump", p.id, p.global_position])
func request(p: Pawn, r: Array) -> void: if r.size() and r[0] == "heal": _heal(p)
func _heal(p: Pawn) -> void:
	if int(kits.get(p.id, 0)) <= 0 or p.hp >= 99.0 or not p.alive or p.heal_t > 0.0: return
	kits[p.id] -= 1; p.heal_t = 0.75; m.emit_ev("stim", [p.id]); m.emit_ev("br", ["kits", p.id, kits[p.id]], p.id if not p.bot else Match.NOBODY)
func _zone(dt: float) -> void:
	zone.t -= dt; var st: int = zone.st
	if zone.t <= 0.0:
		if zone.go or st < 0:
			if zone.go: zone.r = zone.nr; zone.c = zone.nc
			st += 1; if st >= STAGES.size(): zone.t = 999.0; zone.go = false; return
			zone.st = st; zone.go = false; zone.t = STAGES[st][0]; var nr: float = zone.r * STAGES[st][2] if st > 0 else _r0() * STAGES[0][2]; var a := m.rng.randf() * TAU; var k: float = maxf(0.0, zone.r - nr) * sqrt(m.rng.randf()) * 0.75 if st > 0 else _r0() * 0.35 * m.rng.randf(); zone.nc = (zone.c as Vector2) + Vector2(cos(a), sin(a)) * k; zone.nr = nr; m.emit_ev("zone", ["STORM SHIFTING" if st > 0 else "SAFE ZONE MARKED", "NEXT CIRCLE ON THE MAP"]); m.emit_ev("vo", ["zone_warn", -1]); if st in [1, 3]: _airdrop()
		else: zone.go = true; zone.t = STAGES[st][1]; zone.sc = zone.c; zone.sr = zone.r; m.emit_ev("zone", ["STORM CLOSING", "MOVE TO THE SAFE ZONE"]); m.emit_ev("vo", ["zone_move", -1])
	if zone.go: var u := clampf(1.0 - zone.t / float(STAGES[st][1]), 0, 1); zone.r = lerpf(zone.sr, zone.nr, u); zone.c = (zone.sc as Vector2).lerp(zone.nc, u)
	dmg_t += dt; if dmg_t >= 1.0:
		dmg_t -= 1.0; if st < 0: return
		for p in m.pawns.values(): if p.alive and not p.in_vehicle and Vector2(p.global_position.x, p.global_position.z).distance_to(zone.c) > zone.r: m.hurt(p, null, STAGES[mini(st, STAGES.size() - 1)][3], 1, "zone", Vector3.ZERO)
func _r0() -> float: var B: Array = m.map.info.bounds; return maxf(B[1][0] - B[0][0], B[1][2] - B[0][2]) * 0.5
func _airdrop() -> void:
	var c: Vector2 = zone.nc; var at := Vector3(c.x + m.rng.randf_range(-0.6, 0.6) * zone.nr, 90.0, c.y + m.rng.randf_range(-0.6, 0.6) * zone.nr); var q := PhysicsRayQueryParameters3D.create(at + Vector3(0, 60, 0), at - Vector3(0, 200, 0), 1); var h := m.space.intersect_ray(q); var g: float = h.position.y if not h.is_empty() else 0.0; drops.append({"p": at, "g": g}); m.emit_ev("br", ["drop", at, g]); m.emit_ev("zone", ["AIRDROP INBOUND", "ELITE GEAR"])
func on_kill(v: Pawn, by: Pawn, w: String) -> void:
	alive_n = 0; for p in m.pawns.values(): if p.alive: alive_n += 1
	place[v.id] = alive_n + 1; for g in v.guns: if g.id != "warden": _put("wpn", v.global_position + _jit(0.7), g.get("tier", 0), {"id": g.id, "att": g.att, "camo": g.camo})
	if v.guns.size(): _put("ammo", v.global_position + _jit(0.8), 0)
	if v.armor > 40.0: _put("armor", v.global_position + _jit(0.9), 1 if v.armor > 95.0 else 0)
	if int(kits.get(v.id, 0)) > 0: _put("heal", v.global_position + _jit(0.9), 0)
	if by and by != v and by.bot == false: by.score += 50
	if alive_n <= 1 and not ended:
		ended = true; var win: Pawn = null; for p in m.pawns.values(): if p.alive: win = p; place[p.id] = 1
		m.end({"winner": win.id if win else 0, "ffa": true, "mode": id, "places": place})
	elif not v.bot and m.net == null: _leave(v)
func _leave(v: Pawn) -> void:
	## a solo player sees the result shortly after going down
	await m.get_tree().create_timer(5.5).timeout; if is_instance_valid(m) and not ended and is_instance_valid(v): ended = true; m.end({"winner": 0, "ffa": true, "mode": id, "place": place.get(v.id, 0), "places": place})
func pick_spawn(_p: Pawn) -> Dictionary: return {"pos": plane.a, "yaw": _plane_yaw()}
func extra_pub() -> void: pub["zone"] = zone; pub["alive"] = alive_n; pub["phase"] = phase; pub["clock"] = zone.t
func sync(p: Dictionary) -> void: zone = p.get("zone", zone); alive_n = p.get("alive", alive_n); phase = p.get("phase", phase)
func client_tick(dt: float) -> void:
	if m.state != "live": return
	zone.t = maxf(0.0, zone.t - dt); if zone.go and zone.st >= 0 and zone.st < STAGES.size(): var u := clampf(1.0 - zone.t / float(STAGES[zone.st][1]), 0, 1); zone.r = lerpf(zone.sr, zone.nr, u); zone.c = (zone.sc as Vector2).lerp(zone.nc, u)
	for p in m.pawns.values(): if p.in_vehicle and phase == "plane": p.global_position = plane_pos()
	for d in drops: d.p.y = maxf(d.g, d.p.y - 9.0 * dt)
	_draw_world(dt)
## replicated mode events, called for everyone
func on_br(a: Array) -> void:
	match a[0]:
		"plane": plane = {"a": a[1], "b": a[2], "t": a[3], "dur": a[4]}; phase = "plane"; total = a[5]; alive_n = total; if not m.authority: for p in m.pawns.values(): p.in_vehicle = true; p.regen = false
		"jump": if not m.authority and m.pawns.has(a[1]): var p: Pawn = m.pawns[a[1]]; p.in_vehicle = false; if p.local: p.freefall = true; p.floor_ = false; p.global_position = a[2]; p.vel = (plane.b - plane.a).normalized() * 40.0
		"loot": if not m.authority: loot[a[1].id] = a[1]
		"gone":
			if not m.authority: loot.erase(a[1])
			if nodes.has(a[1]): nodes[a[1]].queue_free(); nodes.erase(a[1])
		"guns":
			if not m.authority and m.pawns.has(a[1]):
				var p: Pawn = m.pawns[a[1]]
				p.guns.clear()
				for g in a[2]: var n := p.make_gun(g); n.mag = g.mag; n.res = g.res; n["tier"] = g.tier; p.guns.append(n)
				p.cur = a[3]; p.swap_t = 0.45
			if m.me and a[1] == m.me.id and m.player: m.player.on_event("equip", 0)
		"kits": kits[a[1]] = a[2]
		"drop":
			if not m.authority: drops.append({"p": a[1], "g": a[2]})
			crates.append({"p": a[1], "g": a[2], "n": null, "t": m.time})
		"landed":
			if m.fx: m.fx.boom("smoke", a[1])
			if not m.authority: drops.clear()
# ---- bots -------------------------------------------------------------------------------------
func goal(b: BotBrain) -> Vector3:
	var p := b.p; if p.freefall or p.chute or p.in_vehicle: return bot_land.get(p.id, Vector3.ZERO)
	var g := p.global_position; var c: Vector2 = zone.nc; var out := Vector2(g.x, g.z).distance_to(c) > float(zone.nr) * 0.9; if zone.st >= 0 and out and (zone.go or zone.t < 28.0): var a := float(p.id) * 2.4; var r: float = zone.nr * 0.55 * fmod(p.id * 0.37, 1.0); return _snap_nav(Vector3(c.x + cos(a) * r, g.y, c.y + sin(a) * r))
	var need_w: bool = p.guns.size() == 0 or p.guns[0].id == "warden"; var best := Vector3.INF; var bd := 90.0 if need_w else 34.0
	for l in loot.values(): if (l.k == "wpn" and need_w) or (l.k == "armor" and p.armor < ARMOR[l.t] * 0.7) or (l.k == "helm" and p.helmet < 20.0) or (l.k == "ammo" and not need_w and p.gun().get("res", 0) < 40): var d: float = g.distance_to(l.p); if d < bd: bd = d; best = l.p
	if best != Vector3.INF: return best
	if b.roam == Vector3.INF or g.distance_to(b.roam) < 6.0 or b.rng.randf() < 0.04: b.roam = _spot_in_zone(b)
	return b.roam
func _spot_in_zone(b: BotBrain) -> Vector3:
	for i in 8: var s: Vector3 = spots[b.rng.randi() % spots.size()]; if Vector2(s.x, s.z).distance_to(zone.nc) < zone.nr * 0.9 and s.distance_to(b.p.global_position) < 190.0: return s
	var c: Vector2 = zone.nc; return _snap_nav(Vector3(c.x + b.rng.randf_range(-0.6, 0.6) * zone.nr, b.p.global_position.y, c.y + b.rng.randf_range(-0.6, 0.6) * zone.nr))
func _snap_nav(q: Vector3) -> Vector3: return NavigationServer3D.map_get_closest_point(m.get_world_3d().navigation_map, q)
# ---- presentation -----------------------------------------------------------------------------
func _visuals() -> void:
	wall_node = MeshInstance3D.new(); var cy := CylinderMesh.new(); cy.top_radius = 1.0; cy.bottom_radius = 1.0; cy.height = 1.0; cy.radial_segments = 96; cy.rings = 1; cy.cap_bottom = false; cy.cap_top = false; wall_node.mesh = cy; var mt := ShaderMaterial.new(); mt.shader = load("res://fx/storm.gdshader"); mt.render_priority = 8; wall_node.material_override = mt; wall_node.custom_aabb = AABB(Vector3(-2, -2, -2), Vector3(4, 4, 4)); m.add_child.call_deferred(wall_node); wall_node.visible = false
	plane_node = GunModel.scene("transport").instantiate(); m.add_child.call_deferred(plane_node); plane_node.visible = false
func _draw_world(dt: float) -> void:
	if wall_node == null: return
	wall_node.visible = zone.st >= 0; wall_node.scale = Vector3(maxf(zone.r, 0.5), 260.0, maxf(zone.r, 0.5)); wall_node.global_position = Vector3(zone.c.x, 80.0, zone.c.y); (wall_node.material_override as ShaderMaterial).set_shader_parameter("rad", zone.r)
	if plane_node:
		for c in plane_node.get_children(): if String(c.name).begins_with("prop"): pass
		plane_node.visible = plane.t >= 0.0 and m.time < plane.t + plane.dur + 6.0; if plane_node.visible: var d: Vector3 = (plane.b - plane.a) / plane.dur; plane_node.global_position = plane.a + d * (m.time - plane.t); plane_node.rotation.y = _plane_yaw()
	for c in crates:
		if c.n == null: c.n = _crate(); m.add_child(c.n)
		c.p.y = maxf(c.g, c.p.y - 9.0 * dt); c.n.global_position = c.p; var ch: Node = c.n.get_node_or_null("chute"); if ch and c.p.y <= c.g + 0.05: ch.queue_free()
	if m.player and m.me:
		var cp := m.player.cam.global_position; Sfx.hum("plane", clampf(1.0 - cp.distance_to(plane_pos()) / 260.0, 0.0, 0.8) if plane.t >= 0.0 and m.time < plane.t + plane.dur + 6.0 else 0.0)
		if m.me.freefall or m.me.chute: Sfx.hum("wind", clampf(m.me.vel.length() / 45.0, 0.1, 1.0), 0.8 + clampf(m.me.vel.length() / 90.0, 0.0, 0.6))
		if zone.st >= 0: var sd := absf(Vector2(cp.x, cp.z).distance_to(zone.c) - zone.r); Sfx.hum("storm", clampf(1.0 - sd / 45.0, 0.0, 0.8))
	near_t -= dt; if near_t > 0.0 or m.player == null: return
	near_t = 0.25; var cam := m.player.cam.global_position; var want: Array = []
	for l in loot.values(): var d: float = cam.distance_squared_to(l.p); if d < 1600.0: want.append([d, l.id])
	want.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0]); var keep := {}; for i in mini(want.size(), 26): keep[want[i][1]] = true
	for k in nodes.keys(): if not keep.has(k): nodes[k].queue_free(); nodes.erase(k)
	var made := 0; for k in keep: if not nodes.has(k) and made < 4: made += 1; nodes[k] = _loot_node(loot[k]); m.add_child(nodes[k]); nodes[k].global_position = loot[k].p
func _crate() -> Node3D:
	var n := Node3D.new(); var b := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(1.6, 1.2, 1.2); b.mesh = bm; b.position.y = 0.6; var mt := ShaderMaterial.new(); mt.shader = load("res://fx/item.gdshader"); mt.set_shader_parameter("col", Color(0.75, 0.35, 0.08)); b.material_override = mt; n.add_child(b); var c := Fx.make_chute(Color(0.75, 0.18, 0.12)); c.name = "chute"; c.position.y = 1.0; n.add_child(c); return n
func _loot_node(l: Dictionary) -> Node3D:
	var n := Node3D.new(); var tc: Color = TIER[l.t]; var ring := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(0.95, 0.95); q.orientation = PlaneMesh.FACE_Y; ring.mesh = q; ring.position.y = 0.02; var rm := ShaderMaterial.new(); rm.shader = load("res://fx/ring.gdshader"); rm.set_shader_parameter("col", tc); ring.material_override = rm; n.add_child(ring)
	if l.k == "wpn": var g := GunModel.new(); n.add_child(g); g.build(l.w.id, l.w.att, l.w.camo); g.rotation = Vector3(0, float(l.id) * 1.7, PI / 2); g.position.y = 0.05
	elif l.k in ["frag", "flash", "smoke", "charge_s"]:
		var s: Node3D = GunModel.scene({"charge_s": "charge"}.get(l.k, l.k)).instantiate()
		s.position.y = 0.08
		if l.k == "charge_s": s.scale = Vector3.ONE * 0.5
		n.add_child(s)
	else:
		var b := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = {"ammo": Vector3(.24, .15, .14), "armor": Vector3(.40, .10, .46), "helm": Vector3(.26, .18, .30), "heal": Vector3(.30, .12, .22)}[l.k]; b.mesh = bm; b.position.y = bm.size.y * 0.5 + 0.01; b.rotation.y = float(l.id); var mt := ShaderMaterial.new(); mt.shader = load("res://fx/item.gdshader"); mt.set_shader_parameter("col", {"ammo": Color(.16, .18, .10), "armor": Color(.10, .115, .13), "helm": Color(.12, .13, .10), "heal": Color(.55, .06, .05)}[l.k]); mt.set_shader_parameter("mark", 1.0 if l.k == "heal" else 0.0); b.material_override = mt; n.add_child(b)
	return n
func draw_top(h: Hud) -> void:
	var cx := h.size.x * 0.5; UI.panel(h, Rect2(cx - 190, 10, 118, 40), Color(0.04, 0.047, 0.055, 0.82), 6); Icon.draw(h, "users", Vector2(cx - 168, 30), 22); UI.text(h, str(alive_n), Vector2(cx - 146, 40), 28, UI.TXT, "cb", 0, false); UI.panel(h, Rect2(cx - 64, 10, 128, 40), Color(0.04, 0.047, 0.055, 0.82), 6); var live: bool = zone.st >= 0; Icon.draw(h, "zone" if not zone.go else "strike", Vector2(cx - 42, 30), 22, UI.ACC if not zone.go else UI.FOE); UI.text(h, UI.mmss(zone.t) if zone.t < 900.0 else "FINAL", Vector2(cx + 14, 40), 27, UI.TXT if not zone.go else UI.FOE, "cb", 1, false); UI.panel(h, Rect2(cx + 72, 10, 118, 40), Color(0.04, 0.047, 0.055, 0.82), 6); Icon.draw(h, "skull", Vector2(cx + 94, 30), 22); UI.text(h, str(m.me.kills), Vector2(cx + 116, 40), 28, UI.TXT, "cb", 0, false)
	var g := Vector2(m.me.global_position.x, m.me.global_position.z); if live and m.me.alive and not m.me.in_vehicle and g.distance_to(zone.c) > zone.r: UI.text(h, "OUTSIDE THE SAFE ZONE  %dm" % roundi(g.distance_to(zone.c) - zone.r), Vector2(cx, 80), 24, Color(UI.FOE, 0.7 + 0.3 * sin(h.t * 7.0)), "cb", 1)
	if m.me.in_vehicle and phase == "plane": UI.text(h, "TAP JUMP TO DROP" if Settings.touch else "PRESS SPACE TO DROP", Vector2(cx, h.size.y * 0.76), 32, Color(UI.ACC, 0.75 + 0.25 * sin(h.t * 5.0)), "hb", 1)
	elif m.me.freefall or m.me.chute: var y := m.me.global_position.y; UI.text(h, "%d M" % roundi(y), Vector2(cx + 150, h.size.y * 0.5), 30, UI.TXT, "cb"); if m.me.freefall: UI.text(h, "JUMP TO OPEN CHUTE", Vector2(cx, h.size.y * 0.76), 24, UI.DIM, "c", 1)
	var k: int = kits.get(m.me.id, 0); if m.me.alive and not m.me.in_vehicle: var r := heal_rect(h.size); UI.panel(h, r, Color(0.04, 0.047, 0.055, 0.66), 7, UI.ACC if m.me.hp < 70.0 and k > 0 else UI.LINE); Icon.draw(h, "heart", r.position + Vector2(24, 23), 22, UI.TXT if k > 0 else UI.DIM); UI.text(h, str(k), r.position + Vector2(44, 32), 24, UI.TXT if k > 0 else UI.DIM, "cb", 0, false); if not Settings.touch: UI.text(h, "H", r.position + Vector2(70, 30), 16, UI.DIM, "c", 0, false)
static func heal_rect(s: Vector2) -> Rect2: return Rect2(s.x * 0.5 + 162, s.y - 78, 90, 46)
func tap(p: Vector2, s: Vector2) -> bool:
	if heal_rect(s).has_point(p): ask_heal(); return true
	return false
func ask_heal() -> void:
	if m.authority: _heal(m.me)
	elif m.net: m.net.request(["mode", "heal"])
func draw_radar(h: Hud, c: Vector2, R: float, tp: Callable) -> void:
	if zone.st < 0: return
	for q in [[zone.nc, zone.nr, Color(1, 1, 1, 0.9)], [zone.c, zone.r, Color(0.35, 0.62, 1.0, 0.95)]]:
		var pts := PackedVector2Array()
		for i in 97:
			var a := i * TAU / 96.0; var w := Vector3(q[0].x + cos(a) * q[1], 0, q[0].y + sin(a) * q[1]); var s: Vector2 = tp.call(w, false)
			if s.distance_to(c) < R: pts.append(s)
			elif pts.size() > 1: h.draw_polyline(pts, q[2], 2.0, true); pts.clear()
			else: pts.clear()
		if pts.size() > 1: h.draw_polyline(pts, q[2], 2.0, true)
	for d in crates: Icon.draw(h, "pack", tp.call(d.p, true), 15, UI.GOLD)
func draw_marks(h: Hud) -> void: for d in crates: if m.time - d.t < 90.0: h._icon_mark(d.p + Vector3(0, 2, 0), "pack", "", UI.GOLD)
