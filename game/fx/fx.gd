class_name Fx
extends Node3D
## Pooled visual effects for a match.
const PMAX := 420; const TMAX := 48; const HMAX := 110; const CMAX := 26; const LMAX := 16; const FMAX := 72
const DUST := {"concrete": Color(.62, .60, .56), "sand": Color(.66, .52, .36), "dirt": Color(.36, .28, .20), "gravel": Color(.52, .47, .40), "metal": Color(.42, .42, .42), "wood": Color(.50, .38, .25), "snow": Color(.90, .92, .96), "tile": Color(.74, .72, .68), "asphalt": Color(.30, .30, .31), "fabric": Color(.55, .47, .34), "grass": Color(.30, .27, .16), "rock": Color(.55, .49, .42), "glass": Color(.7, .78, .8), "rubber": Color(.12, .12, .12)}
const AMOUNT := [0.45, 0.75, 1.0, 1.25] ## share of particles per quality level
var m: Match; var now := 0.0; var pm: MultiMesh; var pi := 0; var pmat: ShaderMaterial; var tm: MultiMesh; var ti := 0; var tmat: ShaderMaterial; var hm: MultiMesh; var hi := 0; var cm: MultiMesh; var cases: Array = []; var lights: Array = [null, null, null]; var guns: Array = []; var nade_nodes := {}; var smoke_t: Array = []; var emit_: Array = []; var quality := 1.0; var flash_q: Array = []; var air := {}; var lsm: MultiMesh; var ls_n := 0; var fm: MultiMesh; var fi := 0; var fb := PackedFloat32Array(); var f_on := false; var mkf: Callable; var ct: Contact
func setup(mm: Match) -> void:
	m = mm; quality = AMOUNT[Settings.gfx()]; var aabb := AABB(Vector3(-600, -100, -600), Vector3(1200, 500, 1200))
	var mk := func(count: int, mesh: Mesh, mat: Material, col: bool) -> MultiMesh:
		var x := MultiMesh.new(); x.transform_format = MultiMesh.TRANSFORM_3D; x.use_colors = col; x.mesh = mesh; x.instance_count = count; var n := MultiMeshInstance3D.new(); n.multimesh = x; n.material_override = mat; n.custom_aabb = aabb; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(n); return x
	mkf = mk; var q := QuadMesh.new(); pmat = ShaderMaterial.new(); pmat.shader = load("res://fx/puffs.gdshader"); pmat.set_shader_parameter("atlas", load("res://fx/atlas.png")); pmat.render_priority = 10; pm = mk.call(PMAX, q, pmat, true); tmat = ShaderMaterial.new(); tmat.shader = load("res://fx/tracer.gdshader"); tmat.render_priority = 9; tm = mk.call(TMAX, q, tmat, false)
	var hmat := ShaderMaterial.new(); hmat.shader = load("res://fx/hole.gdshader"); hmat.set_shader_parameter("tex", load("res://fx/holes.png")); hmat.render_priority = 3; hm = mk.call(HMAX, q, hmat, true)
	var cyl := CylinderMesh.new(); cyl.top_radius = .0036; cyl.bottom_radius = .0044; cyl.height = .034; cyl.radial_segments = 6; cyl.rings = 0; var cmat := ShaderMaterial.new(); cmat.shader = load("res://fx/brass.gdshader"); cm = mk.call(CMAX, cyl, cmat, false)
	for i in PMAX: pm.set_instance_transform(i, Transform3D(Basis(), Vector3(-99, 1, 0)))
	for i in TMAX: tm.set_instance_transform(i, Transform3D(Basis(Vector3.ZERO, Vector3.ZERO, Vector3(-99, 1, 0)), Vector3.ZERO))
	for i in HMAX: hm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))
	for i in CMAX: cm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO)); cases.append(null)
	for i in 3: _light(i, Vector3(0, -999, 0), Vector3.ZERO, 0.0)
	ct = Contact.make(16); add_child(ct)
## type: 0-3 smoke, 4-6 fire, 7-9 star, 10-11 chip, 12 spark, 13 ring, 14 drop, 15 glow
func puff(o: Vector3, v: Vector3, s0: float, s1: float, g: float, life: float, type: int, c: Color, delay := 0.0, stretch := 0.0) -> void:
	pm.set_instance_transform(pi, Transform3D(Basis(Vector3(o.x, v.x, s0), Vector3(o.y, v.y, s1), Vector3(o.z, v.z, g)), Vector3(now + delay, life, type + stretch * 0.1))); pm.set_instance_color(pi, c); pi = (pi + 1) % PMAX
func _lit(p: Vector3) -> Color: var l := m.map.luminance_at(p) * 0.9 + 0.05; return Color(l, l * 0.985, l * 0.95)
func tracer(a: Vector3, b: Vector3, w := 0.02, sp := 420.0) -> void:
	tm.set_instance_transform(ti, Transform3D(Basis(Vector3(a.x, b.x, now), Vector3(a.y, b.y, sp), Vector3(a.z, b.z, w)), Vector3.ZERO)); ti = (ti + 1) % TMAX
static func _rows(a: Vector3, b: Vector3, c: Vector3) -> Basis: return Basis(Vector3(a.x, a.y, a.z), Vector3(b.x, b.y, b.z), Vector3(c.x, c.y, c.z))
func hole(p: Vector3, n: Vector3, sf: String, sz := 0.055) -> void:
	var k: int = {"metal": 1, "wood": 2, "sand": 3, "dirt": 3, "fabric": 3, "snow": 3, "grass": 3, "rubber": 3, "gravel": 3}.get(sf, 0); var up := Vector3.UP if absf(n.y) < 0.9 else Vector3.RIGHT; var b := Basis.looking_at(-n, up).rotated(n, randf() * TAU); hm.set_instance_transform(hi, Transform3D(b.scaled(Vector3.ONE * sz * randf_range(1.6, 2.4)), p + n * 0.006)); hm.set_instance_color(hi, Color(k / 4.0, 0, 0, 0.95)); hi = (hi + 1) % HMAX
## boot prints for the Tracker perk
func footprint(p: Vector3, yaw: float, side: float) -> void:
	if fm == null:
		var mt := ShaderMaterial.new(); mt.shader = load("res://fx/print.gdshader"); mt.render_priority = 4; fm = mkf.call(FMAX, QuadMesh.new(), mt, true); fb.resize(FMAX); fb.fill(-99.0)
		for i in FMAX: fm.set_instance_color(i, Color(0, 0, 0, 0))
	var b := Basis(Vector3.UP, yaw); fm.set_instance_transform(fi, Transform3D((b * Basis(Vector3.RIGHT, -PI * 0.5)).scaled_local(Vector3(0.13, 0.30, 1.0)), p + b.x * side * 0.10 + Vector3(0, 0.025, 0))); fm.set_instance_color(fi, Color(1, 1, 1, 0.75)); fb[fi] = now; fi = (fi + 1) % FMAX; f_on = true
func _prints() -> void:
	f_on = false
	for i in FMAX: var a := 1.0 - (now - fb[i]) / 8.0; if a > -0.2: fm.set_instance_color(i, Color(1, 1, 1, maxf(0.0, a) * 0.75)); f_on = true
## where soldiers touch the ground
func _ground() -> void:
	ct.begin(); var cam := get_viewport().get_camera_3d()
	if cam: for v: PawnView in m.views.values() + m.bodies:
		if not v.shown() or not v.body.visible or v.near_f < 0.3: continue
		var d := cam.global_position.distance_to(v.pos) * cam.fov / 58.0; if d > 34.0 or (d > 3.0 and not cam.is_position_in_frustum(v.pos) and not cam.is_position_in_frustum(v.pos + Vector3(0, 1.2, 0))): continue
		var o := v.sk.global_transform * v.rig.touching(2); var h := m.space.intersect_ray(PhysicsRayQueryParameters3D.create(o + Vector3(0, 0.3, 0), o - Vector3(0, 2.4, 0), 1)); if not h.is_empty(): ct.body(v.rig, h.position, h.normal, v.fade * (1.0 - smoothstep(24.0, 34.0, d)))
	ct.finish()
## beams of every fitted laser, drawn from the emitter to whatever it touches
func _lasers() -> void:
	var n := 0; var cam := get_viewport().get_camera_3d(); if cam == null: return
	for p in m.pawns.values():
		if n + 2 > LMAX: break
		var g: Dictionary = p.gun() if p.alive else {}; if g.is_empty() or String(g.att.get("side", "")) != "l_laser": continue
		var a: Vector3; var o: Vector3 = p.eye_pos(); var d: Vector3 = p.aim_dir(); var k := 0.8
		if p.local:
			var l: Array = m.player.vm.laser_from() if m.player and m.player.vm.visible else []; if l.is_empty(): continue
			a = l[0]; k = l[1]; o = cam.global_position; d = -cam.global_basis.z
		else:
			var v: PawnView = m.views.get(p.id); if v == null or not v.shown() or v.gun == null or v.gun.laser == Vector3.INF or p.sprinting or p.rel_t > 0.0 or cam.global_position.distance_to(p.global_position) > 48.0: continue
			a = v.gun.global_transform * v.gun.laser
		var q := PhysicsRayQueryParameters3D.create(o, o + d * 60.0, 1); var h := m.space.intersect_ray(q); var e: Vector3 = h.position + h.normal * 0.012 if not h.is_empty() else o + d * 60.0
		if lsm == null: var mt := ShaderMaterial.new(); mt.shader = load("res://fx/laser.gdshader"); mt.render_priority = 8; lsm = mkf.call(LMAX, QuadMesh.new(), mt, false); for i in LMAX: _beam(i, a, e, 0.0, 0.0, 0.0)
		_beam(n, a, e, 0.0030, 0.0, k); _beam(n + 1, a, e, 0.020, 1.0, k if not h.is_empty() else 0.0); n += 2
	if lsm: for i in range(n, ls_n): _beam(i, Vector3.ZERO, Vector3.UP, 0.0, 0.0, 0.0)
	ls_n = n
func _beam(i: int, a: Vector3, b: Vector3, w: float, kind: float, k: float) -> void: lsm.set_instance_transform(i, Transform3D(Basis(Vector3(a.x, b.x, w), Vector3(a.y, b.y, kind), Vector3(a.z, b.z, k)), Vector3.ZERO))
func shot(p: Pawn, wid: String, mz: Vector3, hits: Array) -> void:
	var s: Dictionary = DB.W.get(wid, {}); var sup: bool = p.stats().get("sup", false); var loc := p.local; if views_fire(p): pass
	if not sup:
		var c := Color(1.0, .70, .34, 1.0); var z := 0.16 if s.get("c", "") in ["PST", "SMG"] else (0.30 if s.get("c", "") in ["SG", "SR", "LMG"] else 0.21)
		if not loc: puff(mz, Vector3.ZERO, z, z * 1.3, 0, .045, 7 + randi() % 3, c); puff(mz, p.aim_dir() * 1.5, z * .5, z * 1.1, 0, .06, 4 + randi() % 3, c)
		flash_light(mz, Vector3(3.2, 2.2, 1.1) * (1.0 if not loc else 0.7), 5.5, 0.05)
		if randf() < 0.6 * quality and not (loc and p.ads > 0.4): var l := _lit(mz) * Color(.55, .55, .55); l.a = .22; puff(mz, p.aim_dir() * 1.6 + Vector3(0, .4, 0), .05, .42, -.2, .7, randi() % 4, l)
	var tr := true if s.get("pellets", 1) == 1 else false; var prev := mz
	for h in hits:
		var e: Vector3 = h[0]; if tr and prev.distance_to(e) > 3.0 and (randf() < (0.55 if not sup else 0.25) or s.get("c", "") in ["SR", "DMR"]): tracer(prev + (e - prev).normalized() * (0.8 if loc else 0.2), e, 0.011 if loc else 0.014, 520.0 if not loc else 380.0)
		prev = e; if h[2] == "": continue
		if h[3]: _blood(e, h[1])
		else: impact(e, h[1], h[2], s.get("pellets", 1) > 1)
	Sfx.gun(mz, wid, sup, loc, m)
func views_fire(p: Pawn) -> bool:
	if m.views.has(p.id): m.views[p.id].fire(); return true
	return false
func _blood(p: Vector3, n: Vector3) -> void:
	if not Settings.get_v("blood"): return
	var l := _lit(p); var c := Color(.36 * l.r, .025 * l.r, .02 * l.r, .85); for i in int(4 * quality) + 1: puff(p, n * randf_range(.4, 2.2) + Vector3(randf_range(-1, 1), randf_range(-.2, 1.2), randf_range(-1, 1)), .03, randf_range(.12, .26), 5.0, randf_range(.22, .42), 14, c)
func impact(p: Vector3, n: Vector3, sf: String, small := false) -> void:
	hole(p, n, sf, 0.035 if small else 0.055); var cam := get_viewport().get_camera_3d(); var d := cam.global_position.distance_to(p) if cam else 0.0; if d > 70.0 or (small and randf() < 0.4): return
	var l := _lit(p); var c: Color = DUST.get(sf, DUST.concrete); var dc := Color(c.r * l.r, c.g * l.g, c.b * l.b, .62)
	if sf == "metal":
		for i in int(7 * quality): puff(p, (n + Vector3(randf_range(-.8, .8), randf_range(-.5, .9), randf_range(-.8, .8))).normalized() * randf_range(3, 9), .012, .004, 9.0, randf_range(.16, .42), 12, Color(1.0, .66, .28, 1), 0.0, 1.0)
		puff(p, Vector3.ZERO, .10, .03, 0, .06, 15, Color(1, .75, .4, .9)); dc.a = .25
	for i in (1 if d > 30.0 else 2): puff(p + n * .03, n * randf_range(.6, 1.9) + Vector3(0, .25, 0), .05, randf_range(.28, .55) * (0.6 if small else 1.0), .25, randf_range(.45, .9), randi() % 4, dc)
	if sf in ["concrete", "tile", "rock", "wood", "asphalt", "gravel", "glass"] and d < 24.0: for i in int(4 * quality): puff(p, (n + Vector3(randf_range(-.7, .7), randf_range(0, .9), randf_range(-.7, .7))) * randf_range(1.2, 3.4), randf_range(.010, .024), .010, 11.0, randf_range(.35, .7), 10 + randi() % 2, Color(dc.r, dc.g, dc.b, 1))
	if sf in ["sand", "dirt", "snow", "grass"]: puff(p, n * 3.0, .04, .30, 6.0, .42, 14, dc)
	Sfx.at("hit/%s_%d" % [sf if sf in ["concrete", "metal", "wood", "dirt", "sand", "snow", "fabric", "rubber", "tile", "glass"] else "concrete" if sf != "gravel" and sf != "grass" else "dirt", randi() % 4], p, -9.0); if randf() < .08 and sf in ["metal", "concrete"]: Sfx.at("hit/ricochet_%d" % (randi() % 3), p, -8.0)
func casing(o: Vector3, v: Vector3, big := 1.0) -> void:
	var i := randi() % CMAX; cases[i] = {"p": o, "v": v, "r": Vector3(randf() * 6, randf() * 6, 0), "w": Vector3(randf_range(-20, 20), randf_range(-20, 20), 0), "t": 0.0, "s": big, "n": 0}
func boom(k: String, p: Vector3) -> void:
	if nade_nodes.size(): pass
	var cam := get_viewport().get_camera_3d(); var d := cam.global_position.distance_to(p) if cam else 0.0
	match k:
		"knife", "gone": return
		"smoke": smoke_t.append([p, now, now + 12.0, 0.0]); Sfx.at("boom/smoke", p, 0.0); return
		"flash": puff(p, Vector3.ZERO, .4, 3.4, 0, .12, 15, Color(1, 1, 1, 1)); flash_light(p, Vector3(9, 9, 9), 16.0, .14); Sfx.at("boom/flash", p, 4.0); for i in 4: puff(p, Vector3(randf_range(-2, 2), randf_range(0, 2), randf_range(-2, 2)), .2, 1.2, -.3, 1.4, randi() % 4, Color(.6, .6, .6, .4)); return
	var big := 1.7 if k in ["strike", "bomb"] else 1.0; flash_light(p, Vector3(14, 8.5, 3.6) * big, 15.0 * big, .20); puff(p, Vector3.ZERO, .5 * big, 3.0 * big, 0, .10, 15, Color(1, .85, .6, 1)); puff(p + Vector3(0, .1, 0), Vector3.ZERO, .4, 5.5 * big, 0, .22, 13, Color(.9, .8, .7, .30))
	for i in int(9 * quality * big): puff(p, Vector3(randf_range(-1, 1), randf_range(.1, 1.3), randf_range(-1, 1)) * randf_range(2.5, 7.0) * big, .5 * big, randf_range(1.0, 1.9) * big, -1.0, randf_range(.28, .5), 4 + randi() % 3, Color(1.0, randf_range(.38, .62), .13, 1))
	var l := _lit(p); for i in int(11 * quality * big): var g := randf_range(.10, .30); puff(p, Vector3(randf_range(-1, 1), randf_range(.1, 1.2), randf_range(-1, 1)) * randf_range(1.5, 5.5) * big, .6 * big, randf_range(1.8, 3.4) * big, -.35, randf_range(1.2, 2.8), randi() % 4, Color(g * l.r * 1.6, g * l.r * 1.5, g * l.r * 1.4, .85), randf_range(.02, .12))
	for i in int(16 * quality): puff(p, Vector3(randf_range(-1, 1), randf_range(.2, 1.4), randf_range(-1, 1)) * randf_range(5, 15), .03, .01, 11.0, randf_range(.4, .9), 12, Color(1, .6, .22, 1), 0.0, .8)
	for i in int(12 * quality): puff(p, Vector3(randf_range(-1, 1), randf_range(.4, 1.6), randf_range(-1, 1)) * randf_range(4, 11), randf_range(.03, .08), .03, 12.0, randf_range(.7, 1.4), 10 + randi() % 2, Color(.22 * l.r, .20 * l.r, .17 * l.r, 1))
	hole(p - Vector3(0, .1, 0), Vector3.UP, "sand", 0.0) if false else null; Sfx.at("boom/big" if big > 1.0 else "boom/frag_%d" % (randi() % 2), p, 8.0, 1.0, 160.0); if d > 32.0: Sfx.at("boom/distant_%d" % (randi() % 2), p, 2.0, 1.0, 260.0)
func gunship_shot(a: Vector3, b: Vector3) -> void: tracer(a, b, 0.05, 300.0); impact(b, Vector3.UP, "dirt"); if randf() < 0.5: Sfx.at("gun/bulwark_%d" % (randi() % 3), a, 3.0, .7, 220.0)
func flash_light(p: Vector3, c: Vector3, r: float, life: float) -> void:
	var b := 0; for i in 3: if lights[i] == null or (lights[b] != null and lights[i].e < lights[b].e): b = i
	lights[b] = {"p": p, "c": c, "r": r, "e": now + life, "l": life}
func _exit_tree() -> void:
	for i in 3: _light(i, Vector3(0, -999, 0), Vector3.ZERO, 0.0)
func _light(i: int, p: Vector3, c: Vector3, r: float) -> void: RenderingServer.global_shader_parameter_set("iv_l%dp" % i, Vector4(p.x, p.y, p.z, 1.0 / (r * r) if r > 0.0 else 0.0)); RenderingServer.global_shader_parameter_set("iv_l%dc" % i, c)
func drop_gun(id: String, t: Transform3D, v: Vector3) -> void:
	var g := GunModel.new(); add_child(g); g.build(id, {}, "", false, true); g.global_transform = t; guns.append({"n": g, "v": v + Vector3(0, 1.2, 0), "w": Vector3(randf_range(-3, 3), randf_range(-2, 2), randf_range(-4, 4)), "t": 0.0, "s": false}); if guns.size() > 8: guns[0].n.queue_free(); guns.pop_front()
func _process(dt: float) -> void:
	now += dt; if now > 900.0: now = 0.0
	pmat.set_shader_parameter("now", now); tmat.set_shader_parameter("now", now); _lasers(); _ground()
	if f_on and Engine.get_process_frames() % 4 == 0: _prints()
	for i in 3:
		var l: Variant = lights[i]; if l == null: continue
		var k: float = (l.e - now) / l.l
		if k <= 0.0: lights[i] = null; _light(i, Vector3(0, -999, 0), Vector3.ZERO, 0.0)
		else: _light(i, l.p, l.c * k, l.r)
	for i in CMAX:
		var c: Variant = cases[i]; if c == null: continue
		c.t += dt; c.v.y -= 11.0 * dt; c.p += c.v * dt; c.r += c.w * dt
		if c.n < 3 and c.v.y < 0.0:
			var q := PhysicsRayQueryParameters3D.create(c.p + Vector3(0, .1, 0), c.p - Vector3(0, .03, 0), 1); var h := m.space.intersect_ray(q); if not h.is_empty(): c.p = h.position + Vector3(0, .01, 0); c.v = Vector3(c.v.x * .5, -c.v.y * .35, c.v.z * .5); c.n += 1; if c.n == 1: Sfx.at("mech/casing_%d" % (i % 4), c.p, -14.0); if c.n >= 3: c.v = Vector3.ZERO; c.w = Vector3.ZERO; c.r = Vector3(PI / 2, c.r.y, 0)
		if c.n >= 3: c.v = Vector3.ZERO
		if c.t > 3.5: cases[i] = null; cm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO)); continue
		cm.set_instance_transform(i, Transform3D(Basis.from_euler(c.r).scaled(Vector3.ONE * c.s), c.p))
	for s in smoke_t.duplicate():
		if now > s[2]: smoke_t.erase(s); continue
		s[3] -= dt; if s[3] <= 0.0:
			s[3] = .16 if now - s[1] > 1.5 else .035; var l := _lit(s[0] + Vector3(0, 1, 0)); var a := randf() * TAU; var r := sqrt(randf()) * 3.4 * clampf((now - s[1]) / 1.2, .15, 1.0); puff(s[0] + Vector3(cos(a) * r, randf_range(.2, 2.2), sin(a) * r), Vector3(cos(a), .25, sin(a)) * .5, 1.2, randf_range(2.6, 3.8), -.02, randf_range(3.2, 4.6), randi() % 4, Color(.80 * l.r, .81 * l.r, .83 * l.r, .92))
	for g in guns.duplicate():
		g.t += dt
		if not g.s:
			g.v.y -= 11.0 * dt; var n: Node3D = g.n; n.global_position += g.v * dt; n.rotation += g.w * dt; var q := PhysicsRayQueryParameters3D.create(n.global_position + Vector3(0, .3, 0), n.global_position - Vector3(0, .06, 0), 1); var h := m.space.intersect_ray(q)
			if not h.is_empty() and g.v.y < 0.0: g.s = true; n.global_position = h.position + Vector3(0, .035, 0); n.rotation = Vector3(0, n.rotation.y, PI / 2)
		if g.t > 14.0: g.n.queue_free(); guns.erase(g)
	_air("gunship", m.gunship_until > m.time, 34.0, 30.0, 0.35, dt); _air("drone", maxf(maxf(m.uav[0], m.uav[1]), m.uav_ffa.values().max() if m.uav_ffa.size() else 0.0) > m.time, 60.0, 62.0, -0.16, dt)
	# live grenades
	for id in m.nades:
		if not nade_nodes.has(id):
			var k: String = m.nades[id].kind; var nn: Node3D = GunModel.scene({"charge_s": "charge", "knife": "blade"}.get(k, k)).instantiate(); add_child(nn); nade_nodes[id] = nn; if k == "charge_s": nn.scale = Vector3.ONE * .42
			nn.set_meta("spin", Vector3(randf_range(-14, 14), randf_range(-8, 8), randf_range(-14, 14)))
		var x: Node3D = nade_nodes[id]; var n: Dictionary = m.nades[id]; x.global_position = n.p; if not n.rest and not n.stuck: x.rotation += (x.get_meta("spin") as Vector3) * dt
	for id in nade_nodes.keys(): if not m.nades.has(id): nade_nodes[id].queue_free(); nade_nodes.erase(id)
static func make_chute(c: Color) -> Node3D:
	var n := MeshInstance3D.new(); var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var W := 9; var H := 5
	for i in W:
		for j in H:
			var P: Array = []; for q in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]: var u: float = (i + q[0]) / float(W) * 2 - 1; var v: float = (j + q[1]) / float(H) * 2 - 1; P.append(Vector3(u * 3.6, 3.6 + (1 - u * u) * 1.1 + (1 - v * v) * .35, v * 1.5))
			var nn: Vector3 = (P[2] - P[0]).cross(P[1] - P[0]).normalized(); for p in P: st.set_color(c * (0.85 if (i % 2) else 1.1)); st.set_normal(nn); st.add_vertex(p)
	for u in [-0.9, -0.3, 0.3, 0.9]: for e in [-1.2, 1.2]: var a := Vector3(u * 3.6, 3.6 + (1 - u * u) * 1.1, e); for q in [a, a + Vector3(.03, 0, 0), Vector3(signf(u) * .15, 0, 0)]: st.set_color(Color(.1, .1, .1)); st.set_normal(Vector3.UP); st.add_vertex(q)
	n.mesh = st.commit(); var mt := ShaderMaterial.new(); mt.shader = load("res://fx/cloth.gdshader"); n.material_override = mt; return n

## aircraft for kill streaks: orbiting gunship and recon drone
func _air(k: String, on: bool, r: float, h: float, w: float, dt: float) -> void:
	if not on:
		if air.has(k): air[k].queue_free(); air.erase(k)
		return
	if not air.has(k): var n: Node3D = GunModel.scene(k).instantiate(); add_child(n); air[k] = n; n.set_meta("t", 0.0); if k == "drone": n.scale = Vector3.ONE * 1.4
	var x: Node3D = air[k]; var t: float = x.get_meta("t") + dt; x.set_meta("t", t); var a := m.time * w; var far := lerpf(140.0, 0.0, smoothstep(0.0, 3.0, t)); x.global_position = Vector3(cos(a) * (r + far), h + far * 0.15, sin(a) * (r + far)); x.rotation = Vector3(0, -a + (PI if w > 0.0 else 0.0), 0.16)
	for c in x.get_children():
		if c.name == "rotor": c.rotation.y += dt * 24.0
		elif c.name == "tail": c.rotation.x += dt * 30.0
	if k == "gunship" and fmod(t, 0.42) < dt: Sfx.at("amb/rotor", x.global_position, 6.0, 1.0, 160.0, 26.0)
