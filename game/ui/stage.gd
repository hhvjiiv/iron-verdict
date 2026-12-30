class_name Stage
extends Node3D
## Live 3D backdrop of the menus: dusk hangar, the player's operator, party members and a weapon turntable.
const CAM := {"home": [Vector3(4.15, 1.34, 0.62), Vector3(0.0, 1.14, 0.10), 35.0], "wide": [Vector3(7.6, 1.9, 3.4), Vector3(-3.0, 1.5, -0.8), 47.0], "op": [Vector3(3.05, 1.30, 0.30), Vector3(0.0, 1.10, 0.42), 38.0], "face": [Vector3(1.35, 1.62, 0.22), Vector3(0.0, 1.58, 0.12), 34.0], "gun": [Vector3(2.2, 1.55, -1.3), Vector3(2.75, 1.42, -8.0), 36.0], "career": [Vector3(6.0, 2.6, -3.4), Vector3(-2.0, 1.2, 1.6), 44.0]}
class Figure extends Node3D:
	var sk: Skeleton3D; var ap: AnimationPlayer; var rig: BodyRig; var gun: GunModel; var mat: ShaderMaterial; var op := ""; var key := ""; var act_t := 6.0; var label := ""; var base := "idle"; var low := 1.0; var model: Node3D; var shadow: MeshInstance3D
	func dress(o: String, w: Dictionary) -> void:
		if o != op:
			op = o; if model: model.queue_free()
			var f: String = Outfit.OPERATORS.get(o, Outfit.OPERATORS.vanguard).model; model = load("res://actors/models/%s.scn" % f).instantiate(); add_child(model); sk = model.get_node("Skeleton3D"); var b: MeshInstance3D = sk.get_node("Body"); mat = b.mesh.surface_get_material(0).duplicate(); b.set_surface_override_material(0, mat); b.lod_bias = 6.0; mat.set_shader_parameter("team", Vector3(0.1, 0.45, 1.0)); mat.set_shader_parameter("fill", 0.62)
			ap = AnimationPlayer.new(); model.add_child(ap); ap.root_node = NodePath(".."); ap.add_animation_library("", load("res://actors/anims.res")); ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL; rig = BodyRig.new(); sk.add_child(rig); rig.setup(sk); rig.low = 1.0; ap.play("idle"); key = ""; gun = null
			shadow = MeshInstance3D.new(); shadow.mesh = b.mesh; shadow.skin = b.skin; sk.add_child(shadow); shadow.skeleton = NodePath(".."); shadow.layers = 1 << 11; shadow.material_override = SunShadow.dyn_mat()
		var k := str(w); if k != key and w.size():
			key = k; if gun: gun.queue_free()
			gun = GunModel.new(); model.add_child(gun); gun.build(w.id, w.get("att", {}), w.get("camo", ""), false); rig.gun = gun; for m in gun.mats: m.set_shader_parameter("fill", 0.45)
	func emote(n: String) -> void:
		ap.play(n, 0.3)
		act_t = ap.get_animation(n).length
		if gun: gun.visible = false
		rig.arms_w = 0.0; rig.aim_w = 0.0
	func _process(dt: float) -> void:
		if ap == null: return
		act_t -= dt; if act_t <= 0.0 and ap.current_animation != "idle": ap.play("idle", 0.4); act_t = 9999.0
		if ap.current_animation == "idle": rig.arms_w = lerpf(rig.arms_w, 1.0 if gun else 0.0, 1.0 - exp(-dt * 6.0)); rig.aim_w = lerpf(rig.aim_w, 0.55, 1.0 - exp(-dt * 6.0)); if gun: gun.visible = rig.arms_w > 0.6
		ap.advance(dt)
var map: GameMap; var cam: Camera3D; var me: Figure; var mates: Array = []; var gun: GunModel; var gun_key := ""; var view := "home"; var pos := Vector3.ZERO; var tgt := Vector3.ZERO; var fov := 40.0; var t := 0.0; var spin := 0.0; var spin_v := 0.0; var tilt := 0.0; var op_spin := 0.0; var sway := Vector2.ZERO; var gun_a := 0.0; var gun_x := 0.0; var shadow: SunShadow; var zoom := 1.0; var gun_len := 0.8; var dust: MultiMesh; var gun_c := Vector3.ZERO; var snap := true; var ct: Contact
func _ready() -> void:
	map = load("res://maps/lobby/lobby.scn").instantiate(); add_child(map); cam = Camera3D.new(); cam.near = 0.05; cam.far = 320.0; cam.cull_mask = 0xFFFFF & ~((1 << 10) | (1 << 11)); add_child(cam); cam.make_current(); me = Figure.new(); add_child(me); me.rotation.y = -PI * 0.5 + 0.16; var s: Array = Settings.shadow(); shadow = SunShadow.new(); add_child(shadow); shadow.setup(map.v3(map.info.sun_dir), s[0], s[1], 14.0, 1); map.glow(Settings.glow())
	ct = Contact.make(6); add_child(ct); refresh(); _dust(); Sfx.ambience("industrial"); map.update_view(Vector3(3, 1.4, 0), 9.0)
func _dust() -> void:
	## drifting motes in the door light, animated entirely in the vertex shader
	var mi := MultiMeshInstance3D.new(); dust = MultiMesh.new(); dust.transform_format = MultiMesh.TRANSFORM_3D; var q := QuadMesh.new(); q.size = Vector2(0.012, 0.012); dust.mesh = q; dust.instance_count = 110; for i in 110: dust.set_instance_transform(i, Transform3D(Basis(), Vector3(randf_range(-7, 5), randf_range(0.1, 3.6), randf_range(-3.5, 3.5))))
	mi.multimesh = dust; var m := ShaderMaterial.new(); m.shader = load("res://fx/dust.gdshader"); mi.material_override = m; mi.custom_aabb = AABB(Vector3(-9, -1, -6), Vector3(18, 8, 12)); add_child(mi)
func refresh() -> void: var l: Dictionary = Profile.loadout(); me.dress(Profile.d.op, l.primary)
func preview_op(o: String) -> void: me.dress(o, Profile.loadout().primary)
func set_mates(L: Array) -> void:
	while mates.size() > L.size(): mates.pop_back().queue_free()
	for i in L.size():
		if i >= mates.size(): var f := Figure.new(); add_child(f); f.position = [Vector3(-1.0, 0, -1.25), Vector3(-1.0, 0, 1.45), Vector3(-2.1, 0, 0.25)][i]; f.rotation.y = -PI * 0.5 + [0.1, 0.25, 0.15][i]; mates.append(f)
		mates[i].dress(L[i].get("op", "recon"), {"id": ["volk", "viper", "sentinel"][i], "att": {}, "camo": ""}); mates[i].label = L[i].get("name", "")
func show_gun(w: Dictionary) -> void:
	if not is_inside_tree(): return
	var k := str(w); if w.is_empty():
		if gun: gun.queue_free(); gun = null
		gun_key = ""; return
	if k == gun_key: return
	gun_key = k; var keep: bool = gun != null and gun.id == w.id; if gun: gun.queue_free()
	gun = GunModel.new(); add_child(gun); gun.build(w.id, w.get("att", {}), w.get("camo", ""), false); for m in gun.mats: m.set_shader_parameter("fill", 0.55)
	if not keep: gun_a = 0.0; spin = 0.0; tilt = 0.0
	var lo := Vector3(9, 9, 9); var hi := -lo; for c in gun.find_children("*", "MeshInstance3D", true, false): var b: AABB = gun.global_transform.affine_inverse() * c.global_transform * c.get_aabb(); lo = lo.min(b.position); hi = hi.max(b.end)
	gun_c = (lo + hi) * 0.5; gun_len = hi.z - lo.z
func drag(d: Vector2) -> void:
	if view == "gun": spin_v = -d.x * 0.5; spin -= d.x * 0.008; tilt = clampf(tilt + d.y * 0.005, -0.7, 0.7)
	else: op_spin += d.x * 0.010
func _process(dt: float) -> void:
	t += dt; var c: Array = CAM[view]; var k := 1.0 - exp(-dt * 3.4) if not snap else 1.0; snap = false; pos = pos.lerp(c[0], k); tgt = tgt.lerp(c[1], k); fov = lerpf(fov, c[2] / zoom, k); var vp := get_viewport().get_visible_rect().size; var asp := vp.x / maxf(1.0, vp.y); var mp := (get_viewport().get_mouse_position() / vp - Vector2(0.5, 0.5)).limit_length(0.7) if not Settings.touch else Vector2(sin(t * 0.21), cos(t * 0.17)) * 0.3; sway = sway.lerp(mp, 1.0 - exp(-dt * 2.5))
	cam.fov = fov * clampf(2.0 / asp, 0.85, 1.35); cam.position = pos + Vector3(sin(t * 0.33) * 0.012, sin(t * 0.47) * 0.010 - sway.y * 0.05, -sway.x * 0.10); cam.look_at(tgt + Vector3(0, sin(t * 0.29) * 0.006, 0)); map.update_view(cam.position, dt); shadow.update(Vector3(0, 0.5, 0)); me.rotation.y = -PI * 0.5 + 0.16 + op_spin
	# soft key light in front of the operator
	RenderingServer.global_shader_parameter_set("iv_l0p", Vector4(2.9, 2.35, 2.1, 1.0 / 30.0)); RenderingServer.global_shader_parameter_set("iv_l0c", Vector3(2.7, 2.25, 1.75) if view != "gun" else Vector3.ZERO); RenderingServer.global_shader_parameter_set("iv_l1p", Vector4(2.2, 2.4, -2.6, 1.0 / 20.0)); RenderingServer.global_shader_parameter_set("iv_l1c", Vector3(0.5, 0.75, 1.1) if view != "gun" else Vector3(1.6, 1.7, 1.8))
	me.visible = view != "gun"; for f in mates: f.visible = view != "gun"
	ct.begin(); for f: Figure in [me] + mates: if f.visible and f.rig: ct.body(f.rig, f.global_position, Vector3.UP, 1.0)
	ct.finish()
	if view != "op" and view != "face": op_spin = lerpf(op_spin, 0.0, 1.0 - exp(-dt * 4.0))
	if gun:
		gun_a = minf(1.0, gun_a + dt * 2.6); var e := 1.0 - pow(1.0 - gun_a, 3.0); spin_v = lerpf(spin_v, 0.0, 1.0 - exp(-dt * 3.0)); spin += spin_v * dt * 0.4; var f := (Vector3(CAM.gun[1]) - Vector3(CAM.gun[0])).normalized(); var r := f.cross(Vector3.UP).normalized(); var dist := maxf(0.72, gun_len * 1.62); var at: Vector3 = Vector3(CAM.gun[0]) + f * dist - r * dist * 0.055 + Vector3(0, dist * 0.02, 0); var b := Basis(r, tilt) * Basis(Vector3.UP, atan2(-r.x, -r.z) + spin + sin(t * 0.5) * 0.05 + (1.0 - e) * 0.9); gun.visible = view == "gun"; gun.global_transform = Transform3D(b, at + Vector3(0, (1.0 - e) * -0.12 + sin(t * 0.8) * 0.004, 0) - b * gun_c)
