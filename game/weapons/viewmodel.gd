class_name ViewModel
extends Node3D
## First person arms and weapon. Lives under the camera; everything here is cosmetic and driven by the pawn's weapon state.
class Spring3:
	var x := Vector3.ZERO; var v := Vector3.ZERO; var k := 180.0; var d := 18.0
	func _init(kk: float, dd: float) -> void: k = kk; d = dd
	func step(t: Vector3, dt: float) -> Vector3:
		var n := maxi(1, ceili(dt / 0.012)); var h := dt / n
		for i in n: v += ((t - x) * k - v * d) * h; x += v * h
		return x
var arms: Node3D
var sk: Skeleton3D
var rig_r: ArmRig
var rig_l: ArmRig
var gun: GunModel
var wid := ""
var cls := "AR"
var stats := {}
var arm_mat: ShaderMaterial
var act := ""          # current action id in ReloadAnim.T
var act_t := 0.0
var act_len := 1.0
var act_ev := 0
var idle_bolt := 0.0
var ads := 0.0
var sprint := 0.0
var crouch := 0.0
var draw_t := 1.0
var sway := Spring3.new(130, 17)
var swayp := Spring3.new(110, 17)
var kick := Spring3.new(330, 25)
var kickr := Spring3.new(300, 23)
var land := Spring3.new(150, 16)
var phase := 0.0
var bob_amp := 0.0
var cycle := 0.0       # reciprocating part after a shot
var held: Node3D       # grenade or shell in the off hand
var held_id := ""
var pump_after := 0.0
var scoped_hide := false
var T_pocket := Vector3(-0.10, -0.46, 0.12)

var arms_of := ""
func set_operator(op: String) -> void:
	if arms_of == op: return
	arms_of = op; if arms: arms.queue_free()
	arms = (load("res://actors/models/arms_%s.scn" % Outfit.OPERATORS.get(op, Outfit.OPERATORS["vanguard"]).model) as PackedScene).instantiate(); add_child(arms); sk = arms.get_node("Skeleton3D"); var mi: MeshInstance3D = sk.get_node("Body"); arm_mat = mi.mesh.surface_get_material(0).duplicate(); arm_mat.set_shader_parameter("vm", 1.0); mi.set_surface_override_material(0, arm_mat); mi.layers = 2; mi.extra_cull_margin = 8.0; mi.lod_bias = [0.4, 0.8, 8.0, 8.0][Settings.gfx()]
	rig_r = ArmRig.new().setup(sk, "r"); rig_l = ArmRig.new().setup(sk, "l"); arms.position = Vector3(0, -1.62, 0.02)

var built := ""
func equip(id: String, att: Dictionary, camo: String, s: Dictionary) -> void:
	if arms == null: set_operator("vanguard")
	var k := "%s|%s|%s" % [id, att, camo]
	if gun and k == built: gun.reset_parts()
	else: built = k; if gun: gun.queue_free(); gun = null
	if gun == null: arm_mat.set_shader_parameter("peep", Vector4.ZERO); gun = GunModel.new(); add_child(gun); gun.build(id, att, camo, true)
	wid = id; stats = s; cls = DB.W.get(id, {}).get("c", "MEL"); draw_t = 0.0; act = "draw"; act_t = 0.0; act_len = 0.42 if cls == "PST" else 0.55; act_ev = 0; idle_bolt = 0.0; _hold("")

func play(a: String, length: float) -> void:
	act = a; act_t = 0.0; act_len = maxf(0.05, length); act_ev = 0
	if a == "shell": _hold("shell")
	elif a != "throw" and a != "stim": _hold("")
func stop() -> void: act = ""; _hold("")
func busy() -> bool: return act != "" and act != "draw"

func _hold(k: String) -> void:
	if held_id == k: return
	held_id = k; if held: held.queue_free(); held = null
	if k == "": return
	held = GunModel.scene(_item()).instantiate()
	for q in held.get_children(): var m2: ShaderMaterial = q.mesh.surface_get_material(0).duplicate(); m2.set_shader_parameter("vm", 1.0); q.set_surface_override_material(0, m2); q.layers = 2; q.extra_cull_margin = 4.0
	add_child(held)

func fire_kick(s: Dictionary) -> void:
	var p := 1.0 - 0.45 * ads; var h: float = clampf(s.rv, 0.3, 3.2); var r := randf_range(-1, 1)
	kick.v += Vector3(r * 0.10 * h, 0.10 * h, 1.15 + 0.75 * h) * p * (0.9 if cls != "PST" else 0.7); kickr.v += Vector3(38 + 52 * h * (1.6 if cls == "PST" else 1.0), r * 22 * h, r * 46 * h) * p; cycle = 1.0
	if s.modes[0] == "pump": pump_after = 0.16
func on_land(v: float) -> void: land.v += Vector3(0, -clampf(v, 0, 12) * 0.075, 0)
func add_look(dx: float, dy: float) -> void: _look += Vector2(dx, dy)
var _look := Vector2.ZERO

func _fr(f: Vector3, l: Vector3) -> Quaternion: return ArmRig.frame(f, l).get_rotation_quaternion()
func _held(h: Array) -> Array: return [h[0], _fr(h[1], h[2])]
## one of the calculated holds of the left hand on this weapon, moved by o: m magazine, b bolt catch, s slide, t what sits on top
func _part(k: String, o := Vector3.ZERO) -> Array: var h := ArmRig.fit(wid, k, rig_l.palm); return _held([h[0] + o, h[1], h[2]])
## thumb and first finger meet at p
const PINCH := Vector3(1.012, 0.366, 0.683) # along the fingers, toward the index finger, out of the palm, in lengths of the palm
func _pinch(p: Vector3, f: Vector3, l: Vector3, r: ArmRig) -> Array: var q := _fr(f, l); return [p - q * (PINCH * Vector3(1, 1, -1.0 if r.side == "r" else 1.0) * r.palm), q]
## given as seen by the player instead of on the weapon
func _seen(p: Vector3, f: Vector3, l: Vector3) -> Array: var i := gun.transform.affine_inverse(); return [i * p, i.basis.get_rotation_quaternion() * _fr(f, l)]
func _item() -> String: return {"charge_s": "charge", "knife": "blade"}.get(held_id, held_id)

## wrist position and orientation of a named hand target in weapon space
func _target(n: String) -> Array:
	var s := gun.sock; var gv := func(k: String, d: Vector3) -> Vector3: return GunModel.v(s[k]) if s.has(k) else d
	var mg: Vector3 = gv.call("magc", Vector3(0, -.12, -.04)); var ch: Vector3 = gv.call("charge", Vector3(0.03, 0, -.05))
	var under := func(p: Vector3) -> Array: return _held(ArmRig.cup(p, rig_l.palm))
	match n:
		"grip": return _held(ArmRig.fit(wid, "r", rig_r.palm))
		"hand": return _held(ArmRig.support(gun, rig_l.palm))
		"mag", "magin", "magrock": # seated, just below the well, tipped forward out of it
			var o := {"magin": Vector3(0, -0.060, 0.004), "magrock": Vector3(0, -0.040, -0.045)}.get(n, Vector3.ZERO) as Vector3
			if gun.mag_scale != 1.0: var h: Vector3 = ArmRig.fit(wid, "m", rig_l.palm)[0]; o += (gun.base.mag as Transform3D) * h - h
			return _part("m", o)
		"slap": return under.call(mg + Vector3(0, -0.085, 0))
		"magp": return under.call(mg + Vector3(0, -0.028, 0))
		"magpin": return under.call(mg + Vector3(0.0, -0.095, 0.030))
		"pocket" when ArmRig.has_fit(wid, "m") and (ArmRig.fit(wid, "m", 0.0)[2] as Vector3).y > 0.6: return [T_pocket, Quaternion(Vector3.RIGHT, -0.5) * (_part("m")[1] as Quaternion)] # the fist keeps its hold
		"pocket": return [T_pocket, _fr(Vector3(0.5, -0.4, -0.7), Vector3(-0.42, 0.10, -0.90))]
		"pocketup": return [Vector3(-0.36, -0.30, 0.10), Quaternion(Vector3.RIGHT, 0.35) * (_part("t")[1] as Quaternion)]
		"catch": return _part("b", Vector3(-0.022, 0, 0.004))
		"catch2": return _part("b")
		"charge", "chargeb", "boltup", "boltback":
			var o := {"chargeb": Vector3(0, 0, .055), "boltup": Vector3(-.006, .052, 0), "boltback": Vector3(-.006, .052, .085)}.get(n, Vector3.ZERO) as Vector3
			if ch.x < -0.01: return _pinch(ch + o, Vector3(0.45, 0.2, -0.85), Vector3(0.1, 0.95, 0.1), rig_l)
			return _pinch(ch + o, Vector3(-0.50, 0.16, -0.85), Vector3(-0.1, 0.95, 0.15), rig_r)
		"slide": return _part("s")
		"slideb": return _part("s", Vector3(0, 0, 0.036))
		"magtop", "top2": return _part("t")
		"magtopin": return _part("t", Vector3(-0.02, 0.10, 0.05))
		"top": return _part("t", Vector3(0, 0.05, 0))
		"shell": return _pinch(Vector3(-0.05, -0.20, 0.09), Vector3(0.35, 0.35, -0.87), Vector3(-0.5, 0.80, 0.1), rig_l)
		"shellin", "shellin2": return _pinch((gv.call("shells", Vector3(0, -.034, -.02)) as Vector3) + (Vector3(0, -0.020, 0.045) if n == "shellin" else Vector3(0, -0.006, 0.012)), Vector3(0.40, 0.30, -0.87), Vector3(-0.5, 0.80, 0.1), rig_l)
		"show": return _seen(Vector3(-0.150, -0.135, -0.300), Vector3(0.52, 0.18, -0.83), Vector3(-0.25, 0.95, 0.10))
		"wind": return _seen(Vector3(-0.230, -0.030, -0.190), Vector3(0.20, 0.62, -0.75), Vector3(0.30, 0.65, 0.65))
		"release": return _seen(Vector3(-0.085, 0.000, -0.430), Vector3(0.15, 0.10, -0.98), Vector3(0.90, 0.35, 0.10))
		"inject": return _seen(Vector3(-0.085, -0.150, -0.265), Vector3(0.90, 0.12, -0.42), Vector3(0.12, 0.72, -0.68))
	return _target("hand")

func _hand(k: Array, t: float) -> Array:
	var q := ReloadAnim.tgt(k, t); var a := _target(q[0]); var b := _target(q[1]); return [(a[0] as Vector3).lerp(b[0], q[2]), (a[1] as Quaternion).slerp(b[1], q[2]), ArmRig.mix_pose(_pose(q[3]), _pose(q[4]), q[2])]
func _pose(n: String) -> PackedFloat32Array:
	match n:
		"guard", "vert", "support": return ArmRig.support(gun, 0.0)[3]
		"trigger": return ArmRig.fit(wid, "r", 0.0)[3]
		"grip": return ArmRig.fit(wid, "r", 0.0)[4]
		"mag" when ArmRig.has_fit(wid, "m"): return ArmRig.fit(wid, "m", 0.0)[3]
		"flat": return ArmRig.fit(wid, "b", 0.0)[3]
		"over": return ArmRig.fit(wid, "s" if gun.sock.has("pistol") else "t", 0.0)[3]
		"item": return ArmRig.fit(_item(), "h", 0.0)[3] if held else ArmRig.pose("fist")
	return ArmRig.pose(n)

func update(dt: float, st: Dictionary) -> void:
	## st: ads, sprint, crouch, speed, floor, time
	if gun == null: return
	ads = st.ads; sprint = lerpf(sprint, st.sprint, 1.0 - exp(-dt * 11.0)); crouch = lerpf(crouch, st.get("crouch", 0.0), 1.0 - exp(-dt * 8.0)); var e := ads * ads * (3.0 - 2.0 * ads); var hip := 1.0 - e
	var pistol: bool = gun.sock.has("pistol"); var melee := wid == "blade"
	# ---- pose
	var hp := Vector3(0.080, -0.094, -0.315); var hr := Vector3(0.6, 2.4, -2.0)
	if pistol: hp = Vector3(0.055, -0.080, -0.420); hr = Vector3(1.0, 1.6, 0.0)
	elif cls == "SMG": hp = Vector3(0.076, -0.090, -0.300)
	elif cls == "LMG": hp = Vector3(0.090, -0.122, -0.300)
	elif cls in ["SR", "DMR"]: hp = Vector3(0.088, -0.128, -0.330)
	elif cls == "SG": hp = Vector3(0.080, -0.092, -0.300)
	if wid == "kestrel": hp = Vector3(0.084, -0.100, -0.365)
	elif wid == "hornet": hp = Vector3(0.080, -0.118, -0.370)
	var relief := 0.200 if not pistol else 0.42
	if gun.optic: relief = {"o_acog": 0.075, "o_scope": 0.07, "o_marksman": 0.07, "o_holo": 0.215, "o_reddot": 0.225}.get(stats.get("optic_id", ""), 0.2) if not pistol else 0.42
	var ap := Vector3(-gun.aim.x, -gun.aim.y, -relief - gun.aim.z); var pos := hp.lerp(ap, e); var rot := hr * hip
	rot += Vector3(-9.0, 30.0, 9.0) * sprint * hip if not pistol else Vector3(26.0, 8.0, 4.0) * sprint * hip; pos += (Vector3(-0.030, -0.004, 0.030) if not pistol else Vector3(-0.02, -0.05, 0.05)) * sprint * hip
	rot.z += -3.0 * crouch * hip; pos += Vector3(-0.012, 0.006, 0.0) * crouch * hip
	# ---- motion
	var sp: float = st.speed; phase += dt * (sp * 1.32 + 0.5); var amp := clampf(sp / 6.4, 0.0, 1.0) * (1.0 if st.floor else 0.12); bob_amp = lerpf(bob_amp, amp, 1.0 - exp(-dt * 9.0)); var ba := bob_amp * (1.0 - 0.88 * e); var sb := 1.0 + 1.7 * sprint
	pos += Vector3(sin(phase * 1.0) * 0.0062 * sb, -absf(cos(phase)) * 0.0085 * sb + 0.004, 0.0) * ba; rot += Vector3(cos(phase * 2.0) * 0.55, sin(phase) * 0.9 * sb, sin(phase) * 1.3 * sb) * ba
	var tm: float = st.time; var br := (1.0 - 0.72 * e); pos += Vector3(sin(tm * 0.9) * 0.0011, sin(tm * 1.7) * 0.0016, 0) * br; rot += Vector3(sin(tm * 1.3) * 0.22, sin(tm * 0.8) * 0.25, 0) * br
	var lk := _look / maxf(dt, 0.004); _look = Vector2.ZERO; var lim := 9.0 * (1.0 - 0.72 * e); var sr := sway.step(Vector3(clampf(-lk.y * 0.020, -lim, lim), clampf(-lk.x * 0.024, -lim, lim), clampf(-lk.x * 0.018, -lim, lim)), dt); rot += Vector3(sr.x, sr.y, sr.z); var spv := swayp.step(Vector3(clampf(lk.x * 0.00006, -.018, .018), clampf(-lk.y * 0.00005, -.014, .014), 0) * (1.0 - 0.8 * e), dt); pos += spv
	pos += land.step(Vector3(0, 0.012 if not st.floor else 0.0, 0), dt) * (1.0 - 0.6 * e)
	var kp := kick.step(Vector3.ZERO, dt); var kr := kickr.step(Vector3.ZERO, dt); pos += Vector3(kp.x, kp.y * (1 - .7 * e), kp.z) * 0.11; rot += kr * Vector3(0.10 * (1.0 - 0.72 * e), 0.05 * hip, 0.10 * (1.0 - 0.5 * e))
	# ---- action
	var lh: Array; var rh: Array; var bolt := idle_bolt; var turn := 0.0; var u := 0.0; var A: Dictionary = ReloadAnim.T.get(act, {})
	if act != "":
		act_t += dt; u = clampf(act_t / act_len, 0.0, 1.0); var ev: Array = A.get("s", [])
		while act_ev < ev.size() and u >= float(ev[act_ev][0]): Sfx.ui(ev[act_ev][1], -5.0, randf_range(0.96, 1.05)); act_ev += 1
		if A.has("g"): var g := ReloadAnim.num(A.g, u); var k := 1.0 - 0.55 * e if act in ["boltcycle", "pump"] else 1.0; var big := act.begins_with("ar") or act.begins_with("ak") or act in ["belt", "topmag", "shell"]; pos += (Vector3(g[0], g[1], g[2]) * 0.01 + (Vector3(-0.030, 0.052, -0.045) * smoothstep(0.0, 0.16, u if act != "shell" else 1.0) * smoothstep(1.0, 0.86, u if act != "shell" else 0.0) if big else Vector3.ZERO)) * k; rot += Vector3(g[3], g[4], g[5]) * k * (1.45 if big else 1.0)
		if A.has("b") and not A.get("p", false): bolt = maxf(bolt if A.b[0][1] == 0 else 0.0, ReloadAnim.num(A.b, u)[0])
		if A.has("r"): turn = ReloadAnim.num(A.r, u)[0]
	cycle = maxf(0.0, cycle - dt / 0.055)
	var W := Transform3D(Basis.from_euler(Vector3(deg_to_rad(rot.x), deg_to_rad(rot.y), deg_to_rad(rot.z))), pos); gun.transform = W; gun.visible = not scoped_hide; arms.visible = not scoped_hide
	var pumpb := 0.0
	if A.get("p", false): pumpb = ReloadAnim.num(A.b, u)[0]
	gun.set_bolt(maxf(bolt, sin(cycle * PI) if not cls in ["SR", "SG"] or wid == "hammer" else 0.0), turn); if wid == "breacher": gun.set_bolt(pumpb, 0.0, true)
	lh = _hand(A.lh, u) if A.has("lh") else _hand([[0, "hand", "guard"], [1, "hand", "guard"]], 0.0); rh = _hand(A.rh, u) if A.has("rh") else _hand([[0, "grip", "trigger"], [1, "grip", "trigger"]], 0.0)
	if pumpb > 0.0: pass
	if act == "pump": lh[0] = _target("hand")[0] + Vector3(0, 0, pumpb * 0.085)
	if melee: lh = [Vector3(-0.30, -0.30, 0.1), _fr(Vector3(0.4, 0.2, -0.9), Vector3(0, 0.95, 0)), ArmRig.pose("fist")]; rh[2] = ArmRig.pose("fist")
	# magazine follows the hand while detached
	if gun.parts.has("mag"):
		var mg: Node3D = gun.parts.mag
		if A.has("m") and u >= A.m[0] and u < A.m[1]:
			var ref := _target("magtop" if act == "topmag" else ("magp" if pistol else "mag")); var hT := Transform3D(Basis(lh[1] as Quaternion), lh[0]); var rT := Transform3D(Basis(ref[1] as Quaternion), ref[0]); mg.transform = hT * rT.affine_inverse() * (gun.base.mag as Transform3D); mg.visible = not (A.get("drop", false) and u < (A.m[0] + A.m[1]) * 0.5 and u > A.m[0] + 0.16)
		else: mg.transform = gun.base.mag; mg.visible = true
	if act != "" and u >= 1.0: act = ""; if held_id != "shell": _hold("")
	if gun.lens and gun.peep: # cut the tube interior out of the sight picture once the eye is behind it
		var c := gun.transform * (gun.optic.position + gun.lens.position); var on := smoothstep(0.55, 0.85, ads); gun.lens.visible = on > 0.02; gun.lens.scale = Vector3.ONE * maxf(on, 0.02); var r: float = gun.lens_r * 0.985 / maxf(0.01, -c.z) * on
		var pv := Vector4(c.x / -c.z, c.y / -c.z, r, -c.z + 0.001); arm_mat.set_shader_parameter("peep", pv)
		for mt in gun.mats: mt.set_shader_parameter("peep", pv)
	# ---- solve the arms
	sk.reset_bone_poses(); var inv := arms.transform.affine_inverse() * W
	_solve(rig_r, inv, rh, Vector3(0.62, -0.72, 0.30)); _solve(rig_l, inv, lh, Vector3(-0.55, -0.80, 0.16).lerp(Vector3(-0.95, -0.10, 0.10), smoothstep(0.60, 0.72, u) * smoothstep(0.98, 0.86, u) if act == "pistol_e" else 0.0))
	if held:
		var h := Transform3D(Basis(lh[1] as Quaternion), lh[0])
		if held_id == "shell": held.transform = W * Transform3D(Basis(), h * (PINCH * rig_l.palm)); held.visible = u < 0.62 and act == "shell"
		else: var g := ArmRig.fit(_item(), "h", rig_l.palm); held.transform = (W * h * Transform3D(ArmRig.frame(g[1], g[2]), g[0]).affine_inverse()).scaled_local(Vector3.ONE * (0.42 if held_id == "charge_s" else 1.0)); held.visible = not (act == "throw" and u > 0.5)

func _solve(r: ArmRig, inv: Transform3D, h: Array, pole: Vector3) -> void:
	var t: Vector3 = inv * (h[0] as Vector3); var b := inv.basis.orthonormalized() * Basis(h[1] as Quaternion); var rest := sk.get_bone_rest(r.up).origin; var s := sk.get_bone_global_pose(sk.get_bone_parent(r.up)) * rest; var reach := (r.a + r.b) * 0.965; var over := s.distance_to(t) - reach
	sk.set_bone_pose_position(r.up, rest + ((t - s).normalized() * over if over > 0.0 else Vector3.ZERO)); r.solve(t, pole.normalized(), b.x, b.y); r.settle(); r.fingers(h[2])

func muzzle_world() -> Vector3:
	## where the muzzle appears on screen, projected back into the world at arm's length
	var cam := get_parent() as Camera3D; var p := gun.transform * gun.muzzle; var k: float = ViewModel.fov_k; return cam.global_transform * Vector3(p.x * k, p.y * k, p.z)
## laser emitter in world space and how visible the beam should be right now
func laser_from() -> Array:
	if gun == null or gun.laser == Vector3.INF or scoped_hide: return []
	var k := (1.0 - ads) * (1.0 - sprint) * (1.0 if act == "" else (clampf(act_t / act_len, 0.0, 1.0) if act == "draw" else 0.0)); if k < 0.05: return []
	var cam := get_parent() as Camera3D; var p := gun.transform * gun.laser; return [cam.global_transform * Vector3(p.x * fov_k, p.y * fov_k, p.z), k]
static var fov_k := 1.0
