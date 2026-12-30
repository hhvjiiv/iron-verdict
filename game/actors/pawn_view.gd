class_name PawnView
extends Node3D
## Visible body of another combatant: model, animation, weapon, shadow caster and positional sound. Without a pawn it is a body whose owner is back in the match (Match._figure).
const NEAR := [6.0, 10.0, 16.0, 22.0] ## metres within which a soldier keeps every detail, per quality level
const TPF := {"walk": 1.14, "run": 3.14, "jog": 4.87, "sprint": 7.17}
var m: Match; var p: Pawn; var model: Node3D; var sk: Skeleton3D; var ap: AnimationPlayer; var rig: BodyRig; var gun: GunModel; var gun_key := ""; var mat: ShaderMaterial; var op := ""; var shadow: MeshInstance3D; var body: MeshInstance3D
var from := Vector3.ZERO; var pos := Vector3.ZERO; var yaw := 0.0; var cur := ""; var step_d := 0.0; var recoil := 0.0; var dead := false; var dead_t := 0.0; var one := ""; var one_t := 0.0; var vis_t := 0.0; var moving := Vector3.ZERO; var last := Vector3.ZERO; var net_flags := 0; var rel_t := 0.0; var rel_len := 1.0; var fade := 1.0; var chute: Node3D; var hidden_t := 0.0; static var lib: AnimationLibrary; static var scn := {}; static var lite := {}; var full: Mesh; var mid: Mesh; var own := false; var tpp := false; var foot := 1.0; var near_f := 1.0
func setup(mm: Match, pp: Pawn) -> void:
	m = mm; p = pp; if lib == null: lib = load("res://actors/anims.res")
	_model(p.op); visible = false
func _model(o: String) -> void:
	op = o; if model: model.queue_free(); gun = null; gun_key = ""
	var f: String = Outfit.OPERATORS.get(o, Outfit.OPERATORS.vanguard).model; if not scn.has(f): scn[f] = load("res://actors/models/%s.scn" % f)
	if not lite.has(f): lite[f] = [load("res://actors/models/%s_mid.res" % f), load("res://actors/models/%s_far.res" % f)] # tools/lite_bodies.gd
	model = scn[f].instantiate(); add_child(model); sk = model.get_node("Skeleton3D"); body = sk.get_node("Body"); full = body.mesh; mid = lite[f][0]; mat = body.mesh.surface_get_material(0).duplicate(); body.set_surface_override_material(0, mat); body.lod_bias = [0.5, 0.75, 1.0, 1.4][Settings.gfx()]; mat.set_shader_parameter("team", Vector3(0.1, 0.45, 1.0) if m.me == null or not m.enemies(m.me, p) else Vector3(1.0, 0.12, 0.05))
	ap = AnimationPlayer.new(); model.add_child(ap); ap.root_node = NodePath(".."); ap.add_animation_library("", lib); ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	rig = BodyRig.new(); sk.add_child(rig); rig.setup(sk); shadow = MeshInstance3D.new(); shadow.mesh = lite[f][1]; shadow.skin = body.skin; sk.add_child(shadow); shadow.skeleton = NodePath(".."); shadow.layers = 1 << 11; shadow.material_override = SunShadow.dyn_mat(); shadow.lod_bias = 0.6; shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; cur = ""
func on_spawn() -> void:
	dead = false
	visible = true
	if op != p.op: _model(p.op)
	model.visible = not p.net_hidden
	pos = p.global_position; from = pos; last = pos; yaw = p.yaw; one = ""; rel_t = 0.0; fade = 1.0; mat.set_shader_parameter("fade", 1.0); rig.active = true; _play("idle", 0.0)
	if gun: gun.visible = true
func on_death(dir: Vector3, vel: Vector3, wid: String) -> void:
	dead = true; dead_t = 0.0; near_f = 0.0 if own else 1.0; mat.set_shader_parameter("fade", near_f); if own: body.visible = true
	pos = p.global_position; yaw = p.yaw; global_position = pos; rotation.y = yaw; model.visible = true
	var back := dir.dot(-p.fwd()) > 0.0; ap.stop(); _play("death_b" if back and randf() < 0.5 else ("death_d" if back else "death_c"), 0.06, 1.35); rig.active = false; moving = Vector3(vel.x, 0, vel.z) * 0.35 + Vector3(dir.x, 0, dir.z) * (2.6 if wid in ["frag", "strike", "charge_s", "bomb", "longbow", "breacher"] else 0.9)
	if gun: gun.visible = false; m.fx.drop_gun(gun.id, gun.global_transform, moving)
	if chute: chute.queue_free(); chute = null
func on_event(n: String, d: Variant) -> void:
	match n:
		"jump": Sfx.at("step/cloth_0", pos, -8.0)
		"land": if float(d) > 4.0: Sfx.at("step/land", pos, -8.0)
		"slide": Sfx.at("step/slide", pos, -6.0)
		"reload", "shell": rel_t = d; rel_len = d; Sfx.at("mech/mag_out", pos, -4.0)
		"reload_done": Sfx.at("mech/mag_in", pos, -4.0)
		"melee": one = "stab"; one_t = 0.55; Sfx.at("mech/swing", pos, -4.0)
		"windup": one = "throw"; one_t = 0.8
		"mantle": one = "mantle"; one_t = d
func fire() -> void: recoil = 1.0
## enemies the server keeps to itself (NetSession._visible) are not here at all: no picture, no shadow, no steps. Whoever turns up again stands where he is at once
func shown() -> bool: return visible and model.visible
func _appear(on: bool) -> void:
	model.visible = on; if chute: chute.visible = on
	if on: pos = p.global_position; from = pos; last = pos; yaw = p.yaw; moving = Vector3(p.vel.x, 0, p.vel.z); one = ""; one_t = 0.0; rel_t = 0.0; vis_t = 1.0; step_d = -moving.length()
## the local player only leaves a shadow behind unless the camera is outside the body
func ghost(on: bool) -> void:
	body.visible = not on; if gun: gun.visible = not on
	if chute: chute.visible = not on
func muzzle() -> Vector3: return gun.global_transform * gun.muzzle if gun and shown() else p.eye_pos() + p.aim_dir() * 0.6 - Vector3(0, 0.12, 0)
func _play(n: String, bl := 0.16, sp := 1.0) -> void:
	if cur != n: cur = n; ap.play(n, bl, sp)
	else: ap.speed_scale = 1.0; ap.play(n, -1, sp)
func _process(dt: float) -> void:
	if not visible or p == null and not dead: return
	if not own and not dead:
		if model.visible == p.net_hidden: _appear(not p.net_hidden)
		if p.net_hidden: return
	if own and not dead:
		tpp = p.freefall or p.chute; ghost(not tpp); if not tpp and Settings.shadow()[0] == 0: global_position = p.global_position; pos = global_position; yaw = p.yaw; rotation.y = yaw; _weapon(); return
	var cam := get_viewport().get_camera_3d(); if cam == null: return
	if dead:
		dead_t += dt; moving = moving.lerp(Vector3.ZERO, 1.0 - exp(-dt * 5.0)); var np := pos + moving * dt; var q := PhysicsRayQueryParameters3D.create(np + Vector3(0, 0.8, 0), np - Vector3(0, 6, 0), 1); var h := m.space.intersect_ray(q); if not h.is_empty(): np.y = lerpf(pos.y, h.position.y, 1.0 - exp(-dt * 14.0))
		pos = np; global_position = pos; ap.advance(minf(dt, 0.05)); if own: near_f = clampf((cam.global_position.distance_to(sk.global_transform * rig.touching(3)) - 0.75) / 0.75, 0.0, 1.0) # the camera leaves through the back of the head
		if dead_t > 5.0: fade = maxf(0.0, fade - dt * 1.2); shadow.visible = false
		if own or dead_t > 5.0: mat.set_shader_parameter("fade", fade * near_f)
		if fade <= 0.0: visible = false
		return
	shadow.visible = true; var k := 1.0 - exp(-dt * 20.0); var tp := p.global_position; if pos.distance_to(tp) > 3.0: pos = tp
	pos = pos.lerp(tp, k); yaw = lerp_angle(yaw, p.yaw, k); global_position = pos; rotation.y = yaw; var v := p.vel; var hv := Vector3(v.x, 0, v.z); moving = moving.lerp(hv, 1.0 - exp(-dt * 12.0)); var sp := moving.length(); var dist := cam.global_position.distance_to(pos)
	if not own: # step aside for the camera instead of filling the screen
		var nf := clampf((cam.global_position.distance_to(pos + Vector3(0, p.eye * 0.75, 0)) - 0.55) / 0.55, 0.0, 1.0); if absf(nf - near_f) > 0.01: near_f = nf; mat.set_shader_parameter("fade", nf); if gun: gun.visible = nf > 0.45
	var fine: bool = dist * cam.fov / 58.0 < NEAR[Settings.gfx()] * (1.1 if body.mesh == full else 1.0); if fine != (body.mesh == full): body.mesh = full if fine else mid # a scope brings them close
	# distant or hidden bodies animate less often
	vis_t += dt; var on := cam.is_position_in_frustum(pos + Vector3(0, 1, 0)) or dist < 4.0; var every := 0.0 if dist < 22.0 else (0.033 if dist < 45.0 else 0.066); if not on: every = 0.2
	if vis_t < every: return
	var adt := vis_t; vis_t = 0.0; var local := moving.rotated(Vector3.UP, -yaw); var ang := atan2(-local.x, -local.z); var ly := 0.0; var back := false
	if one_t > 0.0: one_t -= adt
	if sp > 0.4 and p.floor_: back = absf(ang) > 1.92; ly = ang if not back else wrapf(ang + PI, -PI, PI); ly = clampf(ly, -1.25, 1.25)
	rig.leg_yaw = lerpf(rig.leg_yaw, ly, 1.0 - exp(-adt * 10.0)); rig.pitch = lerpf(rig.pitch, p.pitch, 1.0 - exp(-adt * 18.0)); recoil = move_toward(recoil, 0.0, adt * 9.0); rig.recoil = recoil; rel_t = maxf(0.0, rel_t - adt); rig.reload = lerpf(rig.reload, 1.0 if rel_t > 0.0 else 0.0, 1.0 - exp(-adt * 12.0)); rig.reload_u = 1.0 - rel_t / maxf(rel_len, 0.01)
	var stand_eye := 1.62; rig.drop = lerpf(rig.drop, clampf(stand_eye - p.eye, 0.0, 0.58) if p.stance != Pawn.PRONE and p.sliding <= 0.0 else 0.0, 1.0 - exp(-adt * 14.0)); rig.low = lerpf(rig.low, 1.0 if p.sprinting else 0.0, 1.0 - exp(-adt * 10.0)); rig.lean = lerpf(rig.lean, 0.16 if p.stance == Pawn.CROUCH else (0.10 if sp > 3.0 else 0.03), 1.0 - exp(-adt * 8.0)); var aw := 1.0; var bodyw := 1.0
	if p.freefall: _play("freefall", 0.3); aw = 0.0; bodyw = 0.0
	elif p.chute: _play("glide", 0.3); aw = 0.0; bodyw = 0.0
	elif not p.ladder.is_empty(): _play("ladder", 0.15, clampf(v.y / 1.4, -2.0, 2.0)); aw = 0.0; bodyw = 0.0
	elif one == "mantle" and one_t > 0.0: _play("mantle", 0.08, 1.0); aw = 0.0; bodyw = 0.0
	elif p.stance == Pawn.PRONE: _play("crawl" if sp > 0.25 else "prone", 0.3, 1.0 if sp < 0.25 else sp / 0.75); bodyw = 0.0; aw = 1.0 if sp < 0.25 else 0.0; rig.drop = 0.0
	elif p.sliding > 0.0: _play("slide", 0.12); bodyw = 0.55
	elif not p.floor_: _play("jump_air", 0.18)
	elif sp < 0.35: _play("idle", 0.18)
	elif p.sprinting: _play("sprint", 0.18, clampf(sp / TPF.sprint, 0.5, 1.5))
	elif sp < 2.2: _play("walk", 0.18, (sp / TPF.walk) * (-1.0 if back else 1.0))
	else: _play("run", 0.18, clampf(sp / TPF.run, 0.6, 1.7) * (-1.0 if back else 1.0))
	if one_t > 0.0 and one in ["stab", "throw"]: aw = 0.0; if cur != one: _play(one, 0.08, 1.6)
	rig.aim_w = lerpf(rig.aim_w, bodyw, 1.0 - exp(-adt * 12.0)); rig.arms_w = lerpf(rig.arms_w, aw, 1.0 - exp(-adt * 14.0)); _weapon(); ap.advance(adt)
	if p.freefall or p.chute: _para()
	elif chute: chute.queue_free(); chute = null
	# footsteps
	if p.floor_ and sp > 1.0:
		step_d += sp * adt
		if step_d > (1.9 if p.sprinting else 1.55):
			step_d = 0.0; foot = -foot; var q := 1.0 if p.stance == Pawn.STAND else 0.35
			if not own and dist < 45.0 and m.me and m.me.has("tracker") and m.enemies(m.me, p): m.fx.footprint(pos, atan2(-moving.x, -moving.z), foot)
			if p.has("deadsilence"): q *= 0.3
			if dist < 26.0 and p.stance != Pawn.PRONE: Sfx.step(pos, p.surf, -15.0 + linear_to_db(maxf(0.05, q)) + (5.0 if p.sprinting else 0.0) + (5.0 if m.me and m.enemies(m.me, p) else -3.0))
func _weapon() -> void:
	var g := p.gun(); if g.is_empty(): return
	var key := "%s|%s|%s" % [g.id, g.att, g.camo]; if key == gun_key: return
	gun_key = key; if gun: gun.queue_free()
	gun = GunModel.new(); model.add_child(gun); gun.build(g.id, g.att, g.camo, false, true); rig.gun = gun; if Settings.shadow()[0]: var gs := MeshInstance3D.new(); gs.mesh = (gun.parts.body as MeshInstance3D).mesh; gs.layers = 1 << 11; gs.material_override = SunShadow.dyn_mat(); gs.lod_bias = 0.4; gs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; gun.add_child(gs)
func _para() -> void:
	if p.chute and chute == null: chute = Fx.make_chute(Color(0.35, 0.42, 0.30)); add_child(chute); chute.position = Vector3(0, 1.4, 0)
