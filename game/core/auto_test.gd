extends Node
## Unattended runs: `shots=2,5,9 out=dir quit=12` saves frames at those times after a match goes live; `log=1` prints statistics.
var times: Array = []; var out := "user://"; var quit_at := 0.0; var t := 0.0; var n := 0; var lg := false; var lt := 0.0; var ms := 0.0; var fr := 0; var worst := 0.0; var base := 0.0; var acts: Array = []
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = 100
	for s in String(Game.args.get("shots", "")).split(",", false): times.append(float(s))
	for s in String(Game.args.get("do", "")).split(";", false): var q := s.split(":", true, 1); acts.append([float(q[0]), q[1]])
	out = Game.args.get("out", "user://"); quit_at = float(Game.args.get("quit", "0")); lg = Game.args.has("log")
func _process(dt: float) -> void:
	# --fixed-fps runs only: drawing is skipped between captures, remove this if GPU particles are ever added
	if Game.args.has("fast") or Game.args.has("nr"): RenderingServer.render_loop_enabled = times.size() > 0 and t > times[0] - 0.12
	var m := Game.match_; if Game.args.has("match") and (m == null or m.state == "warmup" and not Game.args.has("warm")): return
	t += dt; fr += 1; ms += dt; worst = maxf(worst, dt); if m and Game.args.has("trace"): _trace(m, dt)
	while acts.size() and t >= acts[0][0]: _act(acts.pop_front()[1])
	if lg:
		lt += dt; if lt > float(Game.args.get("log", "5")):
			lt = 0.0; var al := 0; if m: for p in m.pawns.values(): al += int(p.alive)
			print("[t=%.0f] fps=%.1f worst=%.0fms draws=%d prims=%dk %s%s" % [t, fr / ms, worst * 1000, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, ("alive=%d score=%s feed=%d phys=%.2fms proc=%.2fms gfx=%d x%.2f yaw=%.0f stick=%s" % [al, m.mode.score, m.feed.size(), Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000, Performance.get_monitor(Performance.TIME_PROCESS) * 1000, Settings.gfx(), get_viewport().scaling_3d_scale, rad_to_deg(m.player.yaw) if m.player else 0.0, m.player.touch.move.snappedf(0.01) if m.player else Vector2.ZERO]) if m else "", (" NET rtt=%dms delay=%dms jit=%.1fms corr=%d in=%dkB out=%dkB me=%s hp=%d" % [m.net.rtt * 1000, m.net.delay * 1000, m.net.jitter * 1000, m.net.corrections, m.net.link.bytes_in / 1024, m.net.link.bytes_out / 1024, m.me.global_position.snappedf(0.1) if m.me else "-", m.me.hp if m.me else 0]) if m and m.net and m.net.link else ""]); fr = 0; ms = 0.0; worst = 0.0
	if times.size() and t >= times[0]:
		times.pop_front(); await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_png("%s/f%02d.png" % [out, n]); n += 1; print("frame %d draws=%d prims=%dk objects=%d" % [n - 1, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME)])
	if quit_at > 0.0 and t > quit_at:
		if m: print("RESULT ", m.mode.score, " ", m.pawns.values().map(func(p: Pawn) -> String: return "%s %d/%d" % [p.pname, p.kills, p.deaths]))
		get_tree().quit()
## trace=1: where everybody is, 20 times a second. Printed by a server and by a player's game, tools/tracecheck.gd compares the two
var tt := 0.0
func _trace(m: Match, dt: float) -> void:
	tt += dt; if tt < 0.045: return
	tt = 0.0; var o := PackedStringArray()
	for p in m.pawns.values(): var v: PawnView = m.views.get(p.id); o.append("%d,%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%.1f" % [p.id, p.team, int(p.alive), int(v != null and v.visible and v.model.visible and not v.dead), p.global_position.x, p.global_position.y, p.global_position.z, p.eye, Vector2(p.vel.x, p.vel.z).length()])
	if m.authority: print("TRS %.3f %s" % [m.time, ";".join(o)])
	elif m.me and m.player: var c := m.player.cam; var e := c.global_position; var f := -c.global_basis.z; print("TRC %.3f %d,%d,%.2f,%.2f,%.2f,%.3f,%.3f,%.3f,%.1f %s" % [m.time - m.net.delay, m.me.id, int(m.me.alive), e.x, e.y, e.z, f.x, f.y, f.z, c.fov, ";".join(o)])
func _physics_process(_d: float) -> void:
	var m := Game.match_; if not Game.args.has("dbg") or m == null or m.tick % 300 != 0: return
	print("shots ", m.pawns.values().map(func(p: Pawn) -> String: return "%d/%d m%d r%.1f c%.2f a%.1f sw%.1f th%.1f" % [p.shots, p.shots_hit, p.gun().get("mag", -1), p.rel_t, p.fire_cd, p.ads, p.swap_t, p.throw_t]))
	for b in m.bots.values(): print("%s t%d pos=%s goal=%s path=%d/%d tgt=%s vis=%s hp=%d v=%.1f fl=%s" % [b.p.pname, b.p.team, b.p.global_position.snappedf(0.1), b.goal.snappedf(0.1), b.pi, b.path.size(), b.target.pname if b.target else "-", b.visible, b.p.hp, b.p.vel.length(), b.p.floor_])
## scripted input for unattended interface tests: do="2:pause;3:view=set;4:tap=800,300;6:hold=1424,524,0.5"
func _act(c: String) -> void:
	var q := c.split("=", true, 1); var a := q[1] if q.size() > 1 else ""; var m := Game.match_; var h: Hud = m.player.hud if m and m.player else null; var f := a.split_floats(",")
	match q[0]:
		"pause": h.toggle_pause()
		"view": h.pause.view = a
		"finish": m.mode.finish(int(a))
		"streak": m.me.earned.append(a); m.emit_ev("streak_ready", [a], m.me.id)
		"use": m.player.use_streak(int(a))
		"go": Game.menu.go(a)
		"look": m.player.auto_pilot = false; m.player.yaw = deg_to_rad(-f[0]); m.player.pitch = deg_to_rad(f[1])
		"put": m.me.global_position = Vector3(f[0], f[1], f[2])
		"idle": for b in m.bots.values(): b.idle = true
		"hurt": m.hurt(m.me, null, float(a), 1, "frag", m.me.global_position + Vector3(3, 0, 3))
		"key": var e := InputEventKey.new(); e.physical_keycode = OS.find_keycode_from_string(a); e.keycode = e.physical_keycode; e.pressed = true; Input.parse_input_event(e); await get_tree().process_frame; var u := e.duplicate(); u.pressed = false; Input.parse_input_event(u)
		"tap", "hold", "drag": _finger(q[0], f)
		"click": var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.position = Vector2(f[0], f[1]); e.global_position = e.position; var mv := InputEventMouseMotion.new(); mv.position = e.position; mv.global_position = e.position; Input.parse_input_event(mv); await get_tree().process_frame; e.pressed = true; Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame; var u := e.duplicate(); u.pressed = false; Input.parse_input_event(u)
		"shadow": _shadow()
		"sety": h.pause.scrolls["set.0"].y = float(a); h.pause.scrolls["set.0"].v = 0.0
		"scr": var im: Im = h.pause if h and h.pause else Game.menu; print("[test] scroll ", im.scrolls, " drag=", im.drag, " down=", im.down, " ptr=", im.ptr, " panes=", im.panes.keys().map(func(k: String) -> String: return "%s v=%s pos=%s size=%s inner=%s" % [k, im.panes[k].visible, im.panes[k].position, im.panes[k].size, im.panes[k].inner.position]))
		"print": print("[test] ", a, " ", {"pos": m.me.global_position.snappedf(0.01), "stance": m.me.stance, "sprint": m.me.sprinting, "ads": snappedf(m.me.ads, 0.01), "mag": m.me.gun().get("mag", -1), "cur": m.me.cur, "hp": m.me.hp, "yaw": snappedf(rad_to_deg(m.player.yaw), 0.1)} if m and m.me else "")
var _fid := 0
func _finger(k: String, f: PackedFloat64Array) -> void:
	_fid = (_fid + 1) % 8; var id := _fid; var e := InputEventScreenTouch.new(); e.index = id; e.position = Vector2(f[0], f[1]); e.pressed = true; Input.parse_input_event(e); var p := e.position
	if k == "hold": await get_tree().create_timer(f[2]).timeout
	elif k == "drag": # x0,y0,x1,y1,seconds,hold
		var n := maxi(1, int(f[4] * 60.0)); var d := (Vector2(f[2], f[3]) - p) / n
		for i in n: p += d; var g := InputEventScreenDrag.new(); g.index = id; g.position = p; g.relative = d; Input.parse_input_event(g); await get_tree().process_frame
		if f.size() > 5: await get_tree().create_timer(f[5]).timeout
	else: await get_tree().process_frame; await get_tree().process_frame
	var u := InputEventScreenTouch.new(); u.index = id; u.position = p; u.pressed = false; Input.parse_input_event(u)

func _shadow() -> void:
	var m := Game.match_
	RenderingServer.render_loop_enabled = true
	for i in 4: await RenderingServer.frame_post_draw
	var im := m.player.shadow.vp.get_texture().get_image()
	var o := []
	for i in 9:
		var px := im.get_pixel(im.get_width() * (1 + i % 3) / 4, im.get_height() * (1 + int(i / 3.0)) / 4)
		o.append(snappedf(px.r + px.g / 255.0, 0.001))
	print("[test] shadow map mode ", m.player.shadow.mode, " format ", im.get_format(), " centre depths ", o)
	im.save_png("%s/shadow.png" % out)
