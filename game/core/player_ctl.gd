class_name PlayerCtl
extends Node3D
## Local player: camera, viewmodel, input and all first person feedback.
var m: Match; var cam: Camera3D; var vm: ViewModel; var hud: Hud; var touch: TouchLayer; var shadow: SunShadow
var yaw := 0.0; var pitch := 0.0; var seq := 0; var tap := 0; var held := 0     # tap: one shot buttons waiting for the next tick
var p0 := Vector3.ZERO; var p1 := Vector3.ZERO; var eye0 := 1.62; var fov := 58.0; var shake := 0.0; var roll := 0.0; var punch := Vector3.ZERO; var step_d := 0.0; var dead_t := 0.0; var killer: Pawn; var dead_pos := Vector3.ZERO; var wk := {}; var melee_k := 0; var nade_k := 0; var best_streak := 0; var streaks: Array = []; var start_t := 0.0; var captured := false; var sprint_lock := false; var ads_tog := false; var gyro := Vector2.ZERO; var assist_t: Pawn; var assist_last := Vector2.INF; var breath := 0.0; var scope_sway := Vector2.ZERO; var multi := 0; var multi_t := -9.0; var aim_strike := false; var loadout_i := -1; var in_t := 0.0; var auto_pilot := false; var spect: Pawn; var low_t := 0.0; var pace: Pace; var told := 0; var clock := 0; var see := Vector3.ZERO; var locked := false; var lock_t := 0.0; var voice: VoiceChat
## auto: the game plays by itself, for tests. A link can carry it, so it is refused in online matches (backend only comes from a command line)
func setup(mm: Match) -> void:
	m = mm; process_priority = 10; cam = Camera3D.new(); cam.near = 0.045; cam.far = 900.0 if m.mode.id == "br" else 420.0; cam.cull_mask = 0xFFFFF & ~((1 << 10) | (1 << 11)); cam.keep_aspect = Camera3D.KEEP_HEIGHT; add_child(cam); cam.make_current(); vm = ViewModel.new(); cam.add_child(vm); vm.set_operator(m.me.op if m.me else "vanguard"); vm.visible = false
	shadow = SunShadow.new(); add_child(shadow); _quality(); Settings.changed.connect(_setting)
	var l := CanvasLayer.new(); l.layer = 5; add_child(l); hud = Hud.new(); l.add_child(hud); hud.setup(self); touch = TouchLayer.new(); l.add_child(touch); touch.setup(self); Sfx.ambience(m.map.info.meta.get("ambience", "desert")); Sfx.stop_music(1.5); m.event.connect(hud.on_event); start_t = m.time; auto_pilot = Game.args.has("auto") and (m.net == null or Game.args.has("backend")); fov = Settings.v.fov
	if m.net: voice = VoiceChat.new(); add_child(voice); voice.setup(m); if not Settings.v.ptt and Settings.v.voice: voice.talk(true)
	if m.me: yaw = m.me.yaw; var sp := m.mode.spawns("a"); if sp.size(): cam.global_position = Vector3(sp[0][0], 9.0, sp[0][2]); cam.look_at(Vector3(0, 1, 0))
	if not Settings.touch and DisplayServer.get_name() != "headless" and not auto_pilot: capture(true)
## browsers hand over the pointer only after a click and take it back on Esc, so follow what really happened
func _lock(dt: float) -> void:
	if not Settings.web or Settings.touch or auto_pilot: return
	lock_t += dt
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED: locked = true; captured = true
	elif captured and lock_t > 0.5:
		captured = false
		if locked and not hud.menu_open(): hud.toggle_pause()
		locked = false
func capture(on: bool) -> void: captured = on; lock_t = 0.0; locked = locked and on; Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on else Input.MOUSE_MODE_VISIBLE
func press(b: int) -> void: tap |= b
func chosen_loadout() -> Dictionary: return Profile.loadout(loadout_i)
func muzzle() -> Vector3: return vm.muzzle_world() if vm.gun and not vm.scoped_hide else cam.global_position - cam.global_basis.y * 0.10 - cam.global_basis.z * 0.6
# ---- input ------------------------------------------------------------------------------------
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and captured: var k: float = 0.11 * Settings.v.sens * _zoom_sens(); look(-e.relative.x * k, -e.relative.y * k)
	elif e is InputEventMouseButton and e.pressed:
		if not captured and not Settings.touch and not hud.menu_open(): capture(true); return
		if e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]: press(Cmd.SWAP)
	elif e is InputEventKey and e.physical_keycode == KEY_Y and voice and Settings.v.ptt and not e.echo: voice.talk(e.pressed)
	elif e is InputEventKey and e.pressed and not e.echo: _key(e.physical_keycode)
	elif e is InputEventJoypadButton and e.pressed: _pad(e.button_index)
func _key(k: int) -> void:
	match k:
		KEY_R: press(Cmd.RELOAD)
		KEY_Q: press(Cmd.SWAP)
		KEY_V: press(Cmd.MELEE)
		KEY_G: press(Cmd.LETHAL)
		KEY_4, KEY_T: press(Cmd.TACT)
		KEY_C, KEY_CTRL: press(Cmd.CROUCH)
		KEY_Z: press(Cmd.PRONE)
		KEY_B: press(Cmd.MODE)
		KEY_I: inspect()
		KEY_5, KEY_6, KEY_7: use_streak(k - KEY_5)
		KEY_ESCAPE: if hud.t - hud.pause_t > 0.4: hud.toggle_pause()
		KEY_H: if m.mode.has_method("ask_heal"): m.mode.ask_heal()
func _pad(b: int) -> void:
	match b:
		JOY_BUTTON_X: press(Cmd.RELOAD)
		JOY_BUTTON_Y: press(Cmd.SWAP)
		JOY_BUTTON_B: press(Cmd.CROUCH)
		JOY_BUTTON_RIGHT_STICK: press(Cmd.MELEE)
		JOY_BUTTON_RIGHT_SHOULDER: press(Cmd.LETHAL)
		JOY_BUTTON_LEFT_SHOULDER: press(Cmd.TACT)
		JOY_BUTTON_DPAD_UP: use_streak(0)
		JOY_BUTTON_DPAD_DOWN: press(Cmd.PRONE)
		JOY_BUTTON_START: hud.toggle_pause()
func inspect() -> void: if m.me and m.me.alive and not vm.busy() and m.me.rel_t <= 0.0: vm.play("inspect", 3.4)
func _zoom_sens() -> float:
	if m.me == null or m.me.ads < 0.4: return 1.0
	return (Settings.v.sens_scope if m.me.stats().get("zoom", 1.0) > 2.0 else Settings.v.sens_ads) as float
func look(dx: float, dy: float) -> void:
	## degrees. pulling against the recoil spends it so the sights do not dip afterwards
	if Settings.v.invert: dy = -dy
	if m.me and m.me.alive and dy < 0.0 and m.me.rec.y > 0.0: m.me.rec.y = maxf(0.0, m.me.rec.y + dy)
	yaw = wrapf(yaw + deg_to_rad(dx), -PI, PI); pitch = clampf(pitch + deg_to_rad(dy), -1.45, 1.45); vm.add_look(dx, dy)
func apply(r: Vector2) -> void: yaw += deg_to_rad(-r.x); pitch = clampf(pitch + deg_to_rad(r.y), -1.48, 1.48)
func command() -> Cmd:
	var c := Cmd.new(); seq += 1; c.seq = seq; c.t = m.time; c.b = tap; tap = 0; var me := m.me
	if auto_pilot: return _auto(c)
	if hud.menu_open(): c.yaw = yaw; c.pitch = pitch; c.b = 0; return c
	var kx := float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)); var kz := float(Input.is_physical_key_pressed(KEY_W)) - float(Input.is_physical_key_pressed(KEY_S)); var jx := Input.get_joy_axis(0, JOY_AXIS_LEFT_X); var jz := -Input.get_joy_axis(0, JOY_AXIS_LEFT_Y); if absf(jx) < 0.16: jx = 0.0
	if absf(jz) < 0.16: jz = 0.0
	var v := Vector2(kx + jx + touch.move.x, kz + jz + touch.move.y).limit_length(1.0); c.mx = v.x; c.mz = v.y; c.b |= touch.held
	if captured: if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT): c.b |= Cmd.FIRE
	if captured: if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT): c.b |= Cmd.ADS
	if Input.is_physical_key_pressed(KEY_SPACE) or Input.is_joy_button_pressed(0, JOY_BUTTON_A): c.b |= Cmd.JUMP
	if Input.is_physical_key_pressed(KEY_SHIFT) or Input.is_joy_button_pressed(0, JOY_BUTTON_LEFT_STICK) or touch.sprint: c.b |= Cmd.SPRINT
	if Input.is_physical_key_pressed(KEY_F) or (Input.is_joy_button_pressed(0, JOY_BUTTON_X) and hud.prompt != ""): c.b |= Cmd.USE
	if Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT) > 0.4: c.b |= Cmd.FIRE
	if Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT) > 0.4: c.b |= Cmd.ADS
	if ads_tog: c.b |= Cmd.ADS
	if Settings.v.autofire and assist_t and me and me.alive and _on_target(): c.b |= Cmd.FIRE
	c.yaw = yaw; c.pitch = pitch; return c
func _on_target() -> bool:
	var o := cam.global_position; var d := -cam.global_basis.z; var h: Array = assist_t.ray(o, d, 60.0); return not h.is_empty() and m.los(o, o + d * (float(h[0]) - 0.3), true)
func _auto(c: Cmd) -> Cmd:
	## scripted player for unattended test runs
	if not has_meta("brain"): var b := BotBrain.new(); b.setup(m, m.me, "hardened"); b.on_spawn(); set_meta("brain", b)
	var br: BotBrain = get_meta("brain"); m.bot_budget = 2; if m.me.alive and dead_t > 0.0: br.on_spawn(); dead_t = 0.0
	br.think(1.0 / 60.0); c.b |= br.cmd.b; c.mx = br.cmd.mx; c.mz = br.cmd.mz; vm.add_look(rad_to_deg(wrapf(br.cmd.yaw - yaw, -PI, PI)), rad_to_deg(br.cmd.pitch - pitch)); yaw = br.cmd.yaw; pitch = br.cmd.pitch; c.yaw = yaw; c.pitch = pitch; return c
# ---- aim assist -------------------------------------------------------------------------------
func _assist(dt: float) -> void:
	assist_t = null; var me := m.me; if me == null or not me.alive or captured or auto_pilot: return
	if not Settings.v.assist_on and not Settings.v.autofire: return
	var o := cam.global_position; var f := -cam.global_basis.z; var best := 0.0; var str_: float = Settings.v.assist
	for v in m.pawns.values():
		if not v.alive or v.net_hidden or not m.enemies(me, v): continue
		var c: Vector3 = v.global_position + Vector3(0, v.eye * 0.76, 0); var d := c - o; var l := d.length(); if l > 55.0 or l < 0.8: continue
		var a := acos(clampf(f.dot(d / l), -1, 1)); var cone := atan2(0.9, l) + deg_to_rad(3.4); if a > cone: continue
		var s := 1.0 - a / cone; if s > best and m.los(o, c, true): best = s; assist_t = v
	if assist_t == null or not Settings.v.assist_on: assist_last = Vector2.INF; return
	var c2 := assist_t.global_position + Vector3(0, assist_t.eye * 0.76, 0); var d2 := c2 - o; var ang := Vector2(atan2(-d2.x, -d2.z), atan2(d2.y, Vector2(d2.x, d2.z).length()))
	if assist_last != Vector2.INF: # follow the target a little while it or the player moves
		var dy := wrapf(ang.x - assist_last.x, -PI, PI); var k := 0.46 * str_ * best * (1.15 if me.ads > 0.5 else 0.7); if absf(dy) < 0.2: yaw += dy * k; pitch += (ang.y - assist_last.y) * k * 0.7
	assist_last = ang; if me.ads > 0.05 and me.ads < 0.98 and touch.held & Cmd.ADS or (ads_tog and me.ads < 0.98 and me.ads > 0.02): var e := wrapf(ang.x - yaw, -PI, PI); yaw += e * minf(1.0, dt * 9.0 * str_); pitch += (ang.y - pitch) * minf(1.0, dt * 5.0 * str_)
func friction() -> float: return 1.0 - 0.45 * float(Settings.v.assist) if assist_t and Settings.v.assist_on else 1.0
func _pad_look(dt: float) -> void:
	var x := Input.get_joy_axis(0, JOY_AXIS_RIGHT_X); var y := Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y); var v := Vector2(x, y); var l := v.length(); if l < 0.12: return
	v = v / l * pow((l - 0.12) / 0.88, 1.7) * 210.0 * Settings.v.pad_sens * _zoom_sens() * friction() * dt; look(-v.x, -v.y * 0.72)
func _gyro(dt: float) -> void:
	var g := int(Settings.v.gyro); if g == 0 or m.me == null or (g == 1 and m.me.ads < 0.4): return
	var w := Input.get_gyroscope(); if w.length() < 0.012: return
	var o := DisplayServer.screen_get_orientation(); var s := -1.0 if o == DisplayServer.SCREEN_REVERSE_LANDSCAPE else 1.0; var k: float = Settings.v.gyro_sens * _zoom_sens() * dt * 57.3; look(w.x * k * s, w.y * k * -s) if absf(w.x) + absf(w.y) > 0.0 else null
# ---- frame ------------------------------------------------------------------------------------
func _physics_process(_dt: float) -> void: if m.me: p0 = p1; eye0 = m.me.eye; p1 = m.me.global_position; if p0.distance_to(p1) > 4.0: p0 = p1
func _process(dt: float) -> void:
	if m == null or m.me == null: return
	_lock(dt); var me := m.me; _adaptive(); touch.tick(dt); _pad_look(dt); _gyro(dt); _assist(dt); shake = maxf(0.0, shake - dt * 2.6); in_t += dt
	if me.alive: _alive(me, dt)
	else: _dead(me, dt)
	if Engine.get_process_frames() % 5 == 0: var fw := -cam.global_basis.z; var rq := PhysicsRayQueryParameters3D.create(cam.global_position, cam.global_position + fw * 20.0, 1); var rh := m.space.intersect_ray(rq); see = fw * (20.0 if rh.is_empty() else cam.global_position.distance_to(rh.position))
	m.map.update_view(cam.global_position, dt, see); if Engine.get_process_frames() % 12 == 0: Sfx.indoor = lerpf(Sfx.indoor, 0.0 if m.outdoors(cam.global_position - Vector3(0, 1.2, 0)) else 1.0, 0.5)
	shadow.update(cam.global_position - cam.global_basis.z * 9.0); hud.frame(dt)
func _chase(me: Pawn, dt: float) -> void:
	## outside camera while falling or riding the transport
	var f := Engine.get_physics_interpolation_fraction(); var pos := p0.lerp(p1, f); var d := me.aim_dir(); vm.visible = false; hud.scope = 0.0; var back := 7.5; var foc := pos + Vector3(0, 1.4, 0)
	if me.in_vehicle: back = 34.0; foc = pos
	var want := foc - Basis.from_euler(Vector3(clampf(pitch * 0.7 - 0.18, -1.2, 0.5), yaw, 0)) * Vector3(0, 0, -1) * back; cam.global_position = want; cam.look_at(foc + d * 6.0 if not me.in_vehicle else foc); cam.fov = lerpf(cam.fov, 62.0 + clampf(me.vel.length() * 0.35, 0.0, 16.0), 1.0 - exp(-dt * 3.0))
func _alive(me: Pawn, dt: float) -> void:
	if me.in_vehicle or me.freefall or me.chute: _chase(me, dt); return
	var f := Engine.get_physics_interpolation_fraction(); var pos := p0.lerp(p1, f); var hv := Vector2(me.vel.x, me.vel.z).length(); var s := me.stats(); var e := me.ads * me.ads * (3.0 - 2.0 * me.ads); var zoom: float = s.get("zoom", 1.0); var base: float = Settings.v.fov + (5.0 if me.sprinting else 0.0) + (4.0 if me.sliding > 0.0 else 0.0); fov = lerpf(fov, base, 1.0 - exp(-dt * 10.0)); var t0 := tan(deg_to_rad(fov * 0.5)); var tz := t0 / lerpf(1.0, zoom, e); cam.fov = rad_to_deg(atan(tz)) * 2.0
	var scoped: bool = s.get("scoped", false) and me.ads > 0.86; vm.scoped_hide = scoped; vm.visible = true; hud.scope = clampf((me.ads - 0.80) / 0.2, 0, 1) if s.get("scoped", false) else 0.0
	var k := t0 / tan(deg_to_rad(20.0)) * lerpf(1.0, 1.0 / lerpf(1.0, 1.10, e), 1.0); ViewModel.fov_k = k * tz / t0 / (tz / t0); RenderingServer.global_shader_parameter_set("iv_vm_fov", tan(deg_to_rad(cam.fov * 0.5)) / tan(deg_to_rad(20.0)))
	var amp: float = Settings.v.shake; roll = lerpf(roll, clampf(-me.vel.dot(me.right()) * 0.22, -1.3, 1.3) * (1.0 - e) + (4.5 if me.sliding > 0.0 else 0.0), 1.0 - exp(-dt * 8.0)); punch = punch.lerp(Vector3.ZERO, 1.0 - exp(-dt * 11.0)); var sh := Vector3(sin(in_t * 47.0), cos(in_t * 53.0), sin(in_t * 39.0)) * shake * shake * 1.5 * amp; var bob := sin(vm.phase * 2.0) * 0.016 * vm.bob_amp * (1.0 - e) * (1.6 if me.sprinting else 1.0)
	if scoped: breath += dt; var st := 0.35 if me.stance == Pawn.PRONE else (0.6 if me.stance == Pawn.CROUCH else 1.0); scope_sway = Vector2(sin(breath * 0.9) * 0.10 + sin(breath * 2.1) * 0.03, cos(breath * 1.2) * 0.08) * st * (1.0 + hv * 0.3)
	else: scope_sway = scope_sway.lerp(Vector2.ZERO, dt * 8.0)
	cam.global_position = pos + Vector3(0, me.eye + bob, 0); cam.rotation = Vector3(pitch + deg_to_rad(punch.x + sh.x + scope_sway.y), yaw + deg_to_rad(punch.y + sh.y + scope_sway.x), deg_to_rad(roll + punch.z + sh.z))
	vm.idle_bolt = 1.0 if int(me.gun().get("mag", 1)) <= 0 and s.get("anim", "") in ["ar", "smg", "bullpup", "drum", "pistol"] else 0.0 # stays open on an empty magazine
	vm.update(dt, {"ads": me.ads, "sprint": 1.0 if me.sprinting else 0.0, "crouch": 1.0 if me.stance != Pawn.STAND else 0.0, "speed": hv, "floor": me.floor_, "time": in_t})
	if me.floor_ and hv > 0.9 and me.sliding <= 0.0: step_d += hv * dt; if step_d > (2.05 if me.sprinting else 1.65): step_d = 0.0; Sfx.step(pos, me.surf, (-15.0 if not me.sprinting else -10.0) + (-9.0 if me.stance != Pawn.STAND else 0.0) + (-8.0 if me.has("deadsilence") else 0.0), true); if me.sprinting: Sfx.ui("step/cloth_%d" % (randi() % 3), -16.0)
	if me.hp < 42.0: low_t -= dt; if low_t <= 0.0: low_t = 0.95; Sfx.ui("ui/heart", linear_to_db(clampf((42.0 - me.hp) / 34.0, 0.1, 1.0)))
	if multi_t > -5.0 and m.time - multi_t > 4.0: multi = 0
func _dead(me: Pawn, dt: float) -> void:
	dead_t += dt; vm.visible = false; hud.scope = 0.0; cam.fov = 58.0; ads_tog = false; var tgt: Pawn = killer if killer and killer.alive and killer != me else null
	if m.mode.info.respawn <= 0.0 and dead_t > 3.0:
		if spect == null or not spect.alive: spect = null; for q in m.pawns.values(): if q.alive and q != me and (not m.enemies(me, q) or m.mode.info.teams == 0): spect = q; break
		if spect: var bp := spect.global_position + Vector3(0, 1.7, 0) - spect.fwd() * 2.6 + spect.right() * 0.5; cam.global_position = cam.global_position.lerp(bp, 1.0 - exp(-dt * 9.0)); cam.look_at(spect.global_position + Vector3(0, 1.5, 0) + spect.fwd() * 4.0); return
	var a := dead_pos + Vector3(0, 1.0, 0); var back := Vector3(sin(yaw), 0, cos(yaw)); var want := a + back * minf(2.8, 1.0 + dead_t * 1.6) + Vector3(0, 1.1, 0); var q := PhysicsRayQueryParameters3D.create(a, want, 1); var h := m.space.intersect_ray(q); if not h.is_empty(): want = h.position + h.normal * 0.2
	cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-dt * 6.0)); var look_at_ := tgt.global_position + Vector3(0, 1.3, 0) if tgt and dead_t > 0.8 else dead_pos + Vector3(0, 0.5, 0); var b := Basis.looking_at((look_at_ - cam.global_position).normalized(), Vector3.UP); cam.global_basis = Basis(cam.global_basis.get_rotation_quaternion().slerp(b.get_rotation_quaternion(), 1.0 - exp(-dt * 5.0)))
## trade resolution, and effects if that does not help, for a steady frame rate
func _adaptive() -> void:
	var now := Time.get_ticks_usec(); var real := (now - clock) * 1e-6; clock = now # the engine's own frame time stops growing below 15 frames a second
	if not Settings.v.adaptive or auto_pilot: return
	if pace == null: pace = Pace.new(); told = Settings.gfx(); pace.start(1.0 / maxf(30.0, float(Settings.v.fps) if not Settings.web else 58.0), told, float(Settings.v.pace.get(str(told), 1.0))); if pace.scale < 1.0: _res()
	if pace.step(real):
		if pace.tier != Settings.gfx(): Settings.set_v("gfx", pace.tier)
		_res()
	elif pace.settled():
		if told != pace.tier: if pace.tier < told: hud.toast("GRAPHICS SET TO " + ["LOW", "MEDIUM", "HIGH", "ULTRA"][pace.tier])
		told = pace.tier; var k := str(told); if absf(float(Settings.v.pace.get(k, 1.0)) - pace.scale) > 0.05: Settings.v.pace[k] = snappedf(pace.scale, 0.01); Settings.save() # the next match starts from here
func _res() -> void: get_viewport().scaling_3d_scale = Settings.res() * (pace.scale if pace else 1.0)
func _setting(k: String) -> void:
	if k == "adaptive": pace = null; _res()
	if k == "scale": _res()
	if k == "gfx":
		if pace and pace.tier != Settings.gfx(): Settings.v.pace.erase(str(Settings.gfx())); pace.chosen(Settings.gfx()); told = pace.tier
		_quality(); _res()
## everything the quality level decides, also in the middle of a match
func _quality() -> void:
	var g := Settings.gfx(); var s: Array = Settings.shadow(); shadow.setup(m.map.v3(m.map.info.sun_dir), s[0], s[1], s[2], s[3]); m.map.glow(Settings.glow()); m.fx.quality = Fx.AMOUNT[g]
	for n in m.map.get_node("Static").get_children(): if n is GeometryInstance3D: n.lod_bias = Match.DETAIL[g]
func _exit_tree() -> void: Settings.apply("scale")
# ---- simulation events ------------------------------------------------------------------------
func on_spawn() -> void:
	yaw = m.me.yaw; pitch = 0.0; dead_t = 0.0; killer = null; p0 = m.me.global_position; p1 = p0; vm.set_operator(m.me.op); ads_tog = false; tap = 0; _equip(); hud.on_spawn(); spect = null; assist_last = Vector2.INF; Sfx.muffled = 0.0
func _equip() -> void: var g := m.me.gun(); if not g.is_empty(): vm.equip(g.id, g.att, g.camo, g.st)
func on_death(k: Pawn, wid: String) -> void: killer = k; dead_pos = m.me.global_position; dead_t = 0.0; hud.on_death(k, wid); Settings.buzz(220, 0.9); multi = 0; vm.stop(); aim_strike = false
func on_event(n: String, d: Variant) -> void:
	var s := m.me.stats(); var anim: String = s.get("anim", "ar"); var empty := m.me.rel_empty
	match n:
		"equip": _equip()
		"holster": vm.stop(); Sfx.ui("mech/handle_2", -10.0)
		"reload": vm.play({"ar": "ar", "smg": "ar", "bullpup": "ar", "drum": "ar", "ak": "ak", "drumak": "ak", "pistol": "pistol", "belt": "belt", "topmag": "topmag", "bolt": "bolt" if empty else "ar"}.get(anim, "ar") + ("_e" if empty and not anim in ["belt", "topmag"] else ""), d); if randf() < 0.5: Sfx.squad(0, "reload", cam.global_position, true)
		"shell": vm.play("shell", d)
		"reload_stop": vm.stop()
		"reload_done": pass
		"bolt": vm.play("boltcycle", d); casing(1.5, 0.42)
		"pump": vm.play("pump", d); casing(2.2, 0.2)
		"melee": vm.play("melee", DB.MELEE.time)
		"windup": vm.play("throw", 0.62); vm._hold(d)
		"stim": vm.play("stim", 0.9); vm._hold("stim")
		"jump": Sfx.ui("step/cloth_1", -12.0); punch.x += 0.6
		"land": vm.on_land(d); punch.x -= clampf(float(d) * 0.35, 0.0, 5.0); if float(d) > 3.0: Sfx.ui("step/land", clampf(-20.0 + float(d) * 1.5, -20.0, -3.0))
		"slide": Sfx.ui("step/slide", -6.0); punch.z += 2.0
		"mantle": vm.play("draw", float(d) + 0.25); Sfx.ui("step/cloth_2", -6.0); punch.x += 2.0
		"dry": Sfx.ui("mech/dry", -4.0)
		"mode": Sfx.ui("mech/mode", -4.0); hud.toast(String(d).to_upper())
		"chute": Sfx.ui("ui/whoosh", 2.0); shake = 0.5
func casing(b: float, delay: float) -> void:
	if delay > 0.0: await get_tree().create_timer(delay).timeout
	if vm.gun and is_instance_valid(vm.gun): var e := vm.gun.transform * GunModel.v(vm.gun.sock.get("eject", [0.02, 0, 0])); var o := cam.global_transform * Vector3(e.x * 1.3, e.y * 1.3, e.z); m.fx.casing(o, cam.global_basis * Vector3(randf_range(1.4, 2.4), randf_range(1.2, 2.2), randf_range(-0.2, 0.7)) + m.me.vel, b)
func fired() -> void:
	var s := m.me.stats(); vm.fire_kick(s); shake = minf(0.6, shake + 0.035 * float(s.rv)); if not s.modes[0] in ["bolt", "pump"]: casing(1.0 if s.c in ["AR", "LMG", "DMR"] else 0.75, 0.0)
	Settings.buzz(14 if s.rv < 1.0 else 32, clampf(float(s.rv) * 0.3, 0.15, 0.8)); if m.me.ads < 0.86 and not s.sup: var c := cam.global_transform; var mz := muzzle(); m.fx.puff(mz, m.me.vel, 0.05, 0.075, 0, 0.040, 7 + randi() % 3, Color(1.0, 0.68, 0.32, 0.85)); m.fx.puff(mz - c.basis.z * 0.05, m.me.vel, 0.04, 0.10, 0, 0.05, 4 + randi() % 3, Color(1.0, 0.55, 0.2, 0.6))
func near_miss(mz: Vector3, hits: Array) -> void:
	if hits.is_empty(): return
	var e: Vector3 = hits[-1][0]; var o := cam.global_position; var d := (e - mz); var l := d.length(); if l < 1.0: return
	d /= l; var t := clampf((o - mz).dot(d), 0, l); var q := mz + d * t; if q.distance_to(o) < 1.9 and t > 2.0: Sfx.at("hit/whizz_%d" % (randi() % 4), q, 4.0); shake = maxf(shake, 0.16)
func on_boom(k: String, p: Vector3) -> void:
	if k in ["knife", "gone", "smoke"]: return
	var d := cam.global_position.distance_to(p); shake = maxf(shake, clampf(1.4 - d / 16.0, 0.0, 1.2)); if d < 6.0 and k != "flash": Sfx.muffled = maxf(Sfx.muffled, 0.8 * (1.0 - d / 8.0)); Sfx.ui("boom/ring", -14.0)
	if d < 14.0: Settings.buzz(180, 0.9)
func use_streak(i: int) -> void:
	if i < 0 or i >= streaks.size() or m.me == null or not m.me.alive: return
	var k: String = streaks[i]; streaks.remove_at(i); var at := Vector3.ZERO; if k == "strike": var o := cam.global_position; var q := PhysicsRayQueryParameters3D.create(o, o - cam.global_basis.z * 160.0, 1); var h := m.space.intersect_ray(q); at = h.position if not h.is_empty() else o - cam.global_basis.z * 30.0
	Sfx.ui("ui/equip")
	if m.authority: m.use_streak(m.me, k, at)
	elif m.net: m.net.request(["streak", k, at])
func result(r: Dictionary) -> Dictionary:
	var me := m.me; var ffa: bool = r.get("ffa", false); var win: bool = r.winner == me.id if ffa else r.winner == me.team; return {"kills": me.kills, "deaths": me.deaths, "assists": me.assists, "score": me.score, "win": win, "draw": not ffa and r.winner == -1, "mode": m.mode.id, "map": m.cfg.map, "wk": wk, "streak": best_streak, "caps": me.caps, "heads": me.heads, "melee": melee_k, "nades": nade_k, "time": m.time - start_t, "ranked": m.cfg.get("ranked", false), "online": m.net != null, "shots": me.shots, "hits": me.shots_hit, "place": r.get("place", 0)}
