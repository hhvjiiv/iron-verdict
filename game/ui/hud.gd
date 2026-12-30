class_name Hud
extends Control
## Everything drawn over a live match.
var pc: PlayerCtl; var m: Match; var plate: HudPlate; var ov: ColorRect; var om: ShaderMaterial; var scope := 0.0; var prompt := ""; var show_score := false; var hit_t := 0.0; var hit_kind := 0; var dmg: Array = []; var pops: Array = []; var medals: Array = []; var toast_s := ""; var toast_t := 0.0; var pub := {}; var flash := 0.0; var hurt := 0.0; var heal := 0.0; var big := ""; var big2 := ""; var big_t := 0.0; var big_c := Color.WHITE; var kill_name := ""; var kill_wid := ""; var mini: Texture2D; var cross := 0.0; var res := {}; var res_t := 0.0; var summary := {}; var pause: Control; var chat := false; var cap_v := 0.0; var streak_ready: Array = []; var nums: Array = []; var wtex := {}; var t := 0.0; var hp_show := 100.0; var bomb_ui := {}; var loot: Array = []; var fps := 0.0; var wheel := false; var death_btn: Array = []; var pause_t := -9.0
const NAMES := {"frag": "FRAG", "strike": "PRECISION STRIKE", "sentry": "GUNSHIP", "blade": "MELEE", "fall": "GRAVITY", "bomb": "THE CHARGE", "knife": "THROWING KNIFE", "charge_s": "STICKY CHARGE", "zone": "THE STORM", "car": "VEHICLE"}
func setup(p: PlayerCtl) -> void:
	pc = p; m = p.m; set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; ov = ColorRect.new(); ov.set_anchors_and_offsets_preset(PRESET_FULL_RECT); ov.mouse_filter = MOUSE_FILTER_IGNORE; ov.show_behind_parent = true; om = ShaderMaterial.new(); om.shader = load("res://ui/overlay.gdshader"); ov.material = om; add_child(ov); var f := "res://maps/%s/mini.png" % m.cfg.map; if ResourceLoader.exists(f): mini = load(f)
	plate = HudPlate.new(); add_child(plate); plate.setup(self)
	pub = m.mode.pub; Online.rated.connect(_rated)
## online ranked points come from the service a moment after the match
func _rated(ch: int, got: Array) -> void: if summary.size(): summary.rank = ch; summary["wait"] = false; summary.list.append_array(got)
func menu_open() -> bool: return pause != null or res.size() > 0 or chat
func toast(s: String) -> void: toast_s = s; toast_t = 1.6
func wname(id: String) -> String: return DB.W[id].n if DB.W.has(id) else NAMES.get(id, id.to_upper())
func wicon(id: String) -> Texture2D:
	if not wtex.has(id): var f := "res://ui/wpn/%s.png" % {"charge_s": "charge", "knife": "blade", "bomb": "charge"}.get(id, id); wtex[id] = load(f) if ResourceLoader.exists(f) else null
	return wtex[id]
func pop(s: String, n: int, c := UI.TXT) -> void: pops.push_front([s, n, c, 0.0]); if pops.size() > 5: pops.pop_back()
func announce(a: String, b := "", c := UI.TXT, d := 3.2) -> void: big = a; big2 = b; big_c = c; big_t = d
func mine(id: int) -> bool: return m.me and id == m.me.id
func ally(p: Pawn) -> bool: return p == m.me or not m.enemies(m.me, p)
func on_spawn() -> void: hurt = 0.0; flash = 0.0; if big_t > 0.0 and big == "": big_t = 0.0
func on_death(k: Pawn, wid: String) -> void: kill_name = k.pname if k and k != m.me else ""; kill_wid = wid; streak_ready.clear(); pc.streaks.clear(); medals.clear()
# ---- events -----------------------------------------------------------------------------------
func on_event(n: String, a: Array) -> void:
	var me := m.me; if me == null: return
	match n:
		"mode": pub = a[0]
		"state":
			if a[0] == "live":
				announce(DB.MODES[m.mode.id].n.to_upper(), DB.MODES[m.mode.id].d.to_upper(), UI.TXT, 3.4); Sfx.ui("ui/go"); if m.mode.id != "snd": Sfx.say(m.mode.id)
				if m.mode.id != "br": Sfx.say("go")
		"hit":
			hit_t = 0.30; hit_kind = 2 if a[3] else (1 if a[2] == 0 else (3 if a[4] else 0)); Sfx.ui("ui/hit_head" if a[2] == 0 else ("ui/armor" if a[4] else "ui/hit"), linear_to_db(maxf(0.05, float(Settings.v.hit_vol))) - 3.0); Settings.buzz(10, 0.3)
			if Settings.v.dmg_nums and m.pawns.has(a[0]): var v: Pawn = m.pawns[a[0]]; nums.append([(a[5] if v.net_hidden and a.size() > 5 else v.global_position) + Vector3(randf_range(-.38, .38), v.eye + 0.10 + 0.13 * (nums.size() % 3), 0), str(roundi(a[1])), UI.GOLD if a[2] == 0 else UI.TXT, 0.0])
		"hurt":
			if a[0] == me.id: hurt = minf(1.0, hurt + float(a[2]) / 55.0); if a[1] and a[5] is Vector3: dmg.append([a[5], 1.3]); if dmg.size() > 5: dmg.pop_front()
			pc.punch += Vector3(randf_range(0.5, 1.6), randf_range(-1.2, 1.2), randf_range(-1.6, 1.6)) * clampf(float(a[2]) / 30.0, 0.3, 1.6) * (0.3 if me.has("toughness") else 1.0); Settings.buzz(40, 0.5); if a[2] > 2.0: Sfx.ui("hit/flesh_%d" % (randi() % 4), -8.0)
		"flashed": flash = maxf(flash, clampf(float(a[0]) * 1.3, 0, 1)); Sfx.muffled = maxf(Sfx.muffled, float(a[0])); Sfx.ui("boom/ring", -4.0 + linear_to_db(maxf(0.1, a[0])))
		"kill": _kill(a)
		"medal": if mine(a[0]): _medal({"first": "FIRST BLOOD", "stuck": "STUCK"}.get(a[1], String(a[1]).to_upper()), 50); if a[1] == "first": Sfx.say("first")
		"score": pop(a[0], a[1], UI.ACC); Sfx.ui("ui/capture")
		"vo": if a[1] == -1 or a[1] == me.team: Sfx.say(a[0], a[0] in ["planted", "defused"])
		"vo2": var k: String = a[1] if (a[0] == me.team) else a[2]; if k != "": Sfx.say(k)
		"vo_sq": if m.pawns.has(a[0]): var q: Pawn = m.pawns[a[0]]; if q != me and not q.net_hidden: Sfx.squad(q.id, a[1], q.global_position + Vector3(0, 1.6, 0), ally(q))
		"flag": Sfx.ui("ui/capture" if a[1] == me.team else ("ui/lost" if a[1] >= 0 else "ui/tick")); if a[1] >= 0: toast("%s %s" % ["WE HOLD" if a[1] == me.team else "ENEMY HOLDS", a[0]])
		"hill": announce("NEW HARDPOINT", "MOVE TO THE MARKER", UI.ACC, 2.4); Sfx.ui("ui/match")
		"round": announce("ROUND %d" % a[0], "ATTACK - PLANT THE CHARGE" if a[1] == me.team else "DEFEND THE SITES", UI.TXT, 3.4); Sfx.ui("ui/go"); if mine(a[2]): toast("YOU CARRY THE CHARGE")
		"round_end": var w: bool = a[0] == me.team; announce("ROUND WON" if w else "ROUND LOST", {"eliminated": "TEAM ELIMINATED", "time": "TIME EXPIRED", "defused": "CHARGE DEFUSED", "exploded": "TARGET DESTROYED"}.get(a[1], ""), UI.FRIEND if w else UI.FOE, 4.0); Sfx.ui("ui/match" if w else "ui/lost")
		"bomb": if a[0] == "planted": announce("CHARGE PLANTED AT " + String(a[2]), "", UI.FOE if me.team != m.mode.pub.get("attack", 0) else UI.FRIEND, 2.6); Sfx.ui("ui/beep", 4.0)
		"streak_ready": pc.streaks.append(a[0]); toast(DB.STREAKS[a[0]].n.to_upper() + " READY"); Sfx.ui("ui/unlock")
		"uav": var own: bool = (a[0] == me.team if a[0] >= 0 else mine(a[1])); toast("RECON DRONE ONLINE" if own else "ENEMY RECON DRONE"); if own: Sfx.say("uav")
		"strike":
			Sfx.at("boom/whistle", a[1] + Vector3(0, 6, 0), 8.0, 1.0, 200.0, 24.0)
			if m.pawns.has(a[0]) and ally(m.pawns[a[0]]): Sfx.say("strike")
			if not ally(m.pawns.get(a[0], me)): toast("ENEMY STRIKE INBOUND")
		"gunship": toast("GUNSHIP OVERHEAD")
		"gunshot": m.fx.gunship_shot(a[0], a[1])
		"melee":
			if a[1]: m.fx._blood(a[2], Vector3.UP); Sfx.at("mech/stab", a[2], 0.0)
			if not a[1]: Sfx.at("hit/concrete_%d" % (randi() % 4), a[2], -8.0)
		"stim": if mine(a[0]): heal = 1.0
		"result": _result(a[0])
		"zone": announce(a[0], a[1], UI.TXT, 3.0)
		"pickup": if mine(a[0]): toast(a[1]); Sfx.ui("ui/pick")
func _kill(a: Array) -> void:
	var v: Pawn = m.pawns.get(a[0]); var k: Pawn = m.pawns.get(a[1]); var me := m.me
	if k == me and v != me:
		var hs: bool = a[3]; pop("ELIMINATED " + v.pname.to_upper(), 100, UI.TXT); Sfx.ui("ui/kill", 0.0); Settings.buzz(70 if hs else 50, 0.9); hit_kind = 2; hit_t = 0.4; var w: String = a[2]; var q: Array = pc.wk.get(w, [0, 0]); q[0] += 1; if hs: q[1] += 1; _medal("HEADSHOT", 25)
		pc.wk[w] = q; if w == "blade": pc.melee_k += 1; _medal("CLOSE WORK", 25)
		if w in ["frag", "charge_s", "strike"]: pc.nade_k += 1
		pc.best_streak = maxi(pc.best_streak, me.streak); pc.multi = pc.multi + 1 if m.time - pc.multi_t < 4.0 else 1
		pc.multi_t = m.time; if pc.multi > 1: var mn: String = ["DOUBLE KILL", "TRIPLE KILL", "MULTI KILL"][mini(pc.multi - 2, 2)]; _medal(mn, 25 * pc.multi); Sfx.say(["double", "triple", "multi"][mini(pc.multi - 2, 2)])
		if me.streak in [5, 8, 12]: _medal({5: "KILLING SPREE", 8: "RAMPAGE", 12: "UNSTOPPABLE"}[me.streak], 50); Sfx.say("streak%d" % me.streak)
		if v and v.global_position.distance_to(me.global_position) > 42.0 and DB.W.has(w): _medal("LONGSHOT", 25)
	elif a.size() > 6 and mine(a[6]): pop("ASSIST", 50, UI.DIM); Sfx.ui("ui/tick", 2.0)
	elif v and v != me and ally(v) and v.global_position.distance_to(me.global_position) < 24.0 and randf() < 0.35: Sfx.squad(v.id, "down", v.global_position, true)
func _medal(s: String, n: int) -> void:
	medals.append([s, 0.0])
	if m.authority and m.me: m.me.score += n
	if medals.size() > 3: medals.pop_front()
	Sfx.ui("ui/medal", -4.0)
func _result(r: Dictionary) -> void:
	res = pc.result(r); res["bright"] = "" if res.win else _bright(res); res_t = 0.0; pc.capture(false); Input.mouse_mode = Input.MOUSE_MODE_VISIBLE; Sfx.play_music("victory" if res.win else "defeat", 0.0, false); Sfx.say("draw" if res.draw else ("win" if res.win else "lose"), true); if m.mode.id != "range": summary = Profile.commit(res)
## what went well in a match that was not won: a personal record first, then being the best of the team, then a solid number. Call before the match enters the profile
func _bright(r: Dictionary) -> String:
	var H: Array = Profile.d.history; var k := int(r.kills); if int(r.streak) >= 3 and int(r.streak) > int(Profile.d.stats.best): return "NEW PERSONAL BEST   /   %d ELIMINATIONS IN ONE LIFE" % int(r.streak)
	if H.size() >= 3 and k > 0 and H.all(func(h: Dictionary) -> bool: return k > int(h.k)): return "YOUR MOST ELIMINATIONS IN %d MATCHES   /   %d" % [H.size() + 1, k]
	if m.mode.info.teams == 2:
		for q in [["score", "TOP SCORE ON YOUR TEAM"], ["kills", "MOST ELIMINATIONS ON YOUR TEAM"], ["assists", "MOST ASSISTS ON YOUR TEAM"]]:
			var own := int(m.me.get(q[0])); if own > 0 and m.pawns.values().all(func(p: Pawn) -> bool: return p == m.me or p.team != m.me.team or int(p.get(q[0])) < own): return "%s   /   %s" % [q[1], UI.num(own)]
	if int(r.heads) >= 3: return "%d HEADSHOTS" % int(r.heads)
	if int(r.shots) >= 30 and r.hits / float(r.shots) >= 0.3: return "%d%% ACCURACY" % roundi(100.0 * r.hits / float(r.shots))
	return "%d ELIMINATIONS" % k if k > 1 else ""
func toggle_chat() -> void: wheel = not wheel
func back() -> void:
	if pause: pause.on_back()
	elif res.is_empty(): toggle_pause()
func toggle_pause() -> void:
	if res.size(): return
	pause_t = t
	if pause:
		pause.queue_free()
		pause = null
		if not Settings.touch: pc.capture(true)
	else: pause = load("res://ui/pause.gd").new(); pause.hud = self; get_parent().add_child(pause); pc.capture(false)
	Sfx.ui("ui/open")
func tap(p: Vector2) -> bool:
	for b in death_btn: if (b[0] as Rect2).has_point(p): pc.loadout_i = b[1]; Profile.d.sel = b[1]; Sfx.ui("ui/tap"); return true
	if m.mode.has_method("tap") and m.mode.tap(p, size): return true
	for i in pc.streaks.size(): if p.distance_to(_streak_pos(i)) < 34.0: pc.use_streak(i); return true
	if wheel: var c := ["spot", "thanks", "reload", "smoke"]; for i in 4: if Rect2(size.x - 330, 76 + i * 44, 170, 40).has_point(p): m.emit_ev("vo_sq", [m.me.id, c[i]]); Sfx.squad(0, c[i], pc.cam.global_position, true); wheel = false; return true
	var wr := Rect2(size.x * 0.5 - 150, size.y - 92, 300, 90); if wr.has_point(p) and m.me.alive: pc.press(Cmd.SWAP); return true
	return false
func _streak_pos(i: int) -> Vector2: return Vector2(size.x - 52, 292 - 0.0 - i * 66)
# ---- frame ------------------------------------------------------------------------------------
func frame(dt: float) -> void:
	t += dt; hit_t = maxf(0, hit_t - dt); toast_t = maxf(0, toast_t - dt); big_t = maxf(0, big_t - dt); hurt = maxf(0, hurt - dt * 1.3); heal = maxf(0, heal - dt); var me := m.me; if flash > 0.0: flash = maxf(0.0, flash - dt * (0.22 if flash > 0.5 else 0.42))
	for d in dmg: d[1] -= dt
	dmg = dmg.filter(func(d: Array) -> bool: return d[1] > 0.0); for p in pops: p[3] += dt
	pops = pops.filter(func(p: Array) -> bool: return p[3] < 2.4); if medals.size(): medals[0][1] += dt; if medals[0][1] > 1.25: medals.pop_front()
	for q in nums: q[3] += dt
	nums = nums.filter(func(q: Array) -> bool: return q[3] < 0.8); hp_show = lerpf(hp_show, me.hp, 1.0 - exp(-dt * 12.0)); fps = lerpf(fps, 1.0 / maxf(dt, 0.001), 0.05); if res.size(): res_t += dt
	plate.frame()
	var low := clampf((45.0 - me.hp) / 45.0, 0, 1) if me.alive else 0.55; om.set_shader_parameter("hurt", hurt * 0.75); om.set_shader_parameter("low", low * 0.8); om.set_shader_parameter("flash", pow(flash, 0.6)); om.set_shader_parameter("scope", scope); om.set_shader_parameter("aspect", size.x / size.y); om.set_shader_parameter("now", t); om.set_shader_parameter("heal", heal); prompt = _prompt(); if Settings.gfx() > 0 or Engine.get_process_frames() % 2 == 0 or res.size(): queue_redraw()
func _prompt() -> String:
	var me := m.me; if not me.alive: return ""
	if m.mode is Mode.SnD or m.mode.id == "snd":
		if mine(pub.get("carrier", 0)): for s in pub.get("sites", []): if me.global_position.distance_to(s[1]) < s[2]: return "HOLD TO PLANT"
		var b: Dictionary = pub.get("bomb", {}); if b.size() and me.team != pub.get("attack", 0) and me.global_position.distance_to(b.p) < 1.9: return "HOLD TO DEFUSE"
	if m.mode.has_method("prompt"): return m.mode.prompt(me)
	return ""
func proj(p: Vector3) -> Vector2:
	if pc.cam.is_position_behind(p): return Vector2.INF
	var s := pc.cam.unproject_position(p); return s if absf(s.x) < 9000.0 and absf(s.y) < 9000.0 else Vector2.INF
func _draw() -> void:
	if m == null or m.me == null: return
	var me := m.me; if res.size(): _draw_result(); return
	if scope < 0.5 and me.alive: _cross(me)
	if hit_t > 0.0: _hitmark()
	_radar(me); _marks(me); _tags(me); _flush(); for q in nums: var s := proj(q[0] + Vector3(0, q[3] * 0.7, 0)); if s != Vector2.INF: UI.text(self, q[1], s, 21, Color(q[2], 1.0 - q[3] * 1.2), "cb", 1)
	for d in dmg: _dmg_arc(d)
	if m.mode.has_method("draw_top"): m.mode.draw_top(self)
	if me.alive: _low(me)
	else: _dead(me)
	_popups(); _streaks(); if prompt != "": _use_ui(me)
	if toast_t > 0.0: var a := minf(1.0, toast_t * 3.0); UI.text(self, toast_s, Vector2(size.x * 0.5, size.y * 0.70), 24, Color(UI.TXT, a), "c", 1)
	if big_t > 0.0: var a := minf(1.0, big_t * 2.0); var y := size.y * 0.27; UI.text(self, big, Vector2(size.x * 0.5, y), 58, Color(big_c, a), "h", 1); if big2 != "": UI.text(self, big2, Vector2(size.x * 0.5, y + 32), 22, Color(UI.TXT, a * 0.85), "cm", 1)
	if m.state == "warmup": var left := maxf(0.0, float(m.cfg.get("warmup", 5.0)) - m.state_t); UI.text(self, "MATCH BEGINS IN", Vector2(size.x * 0.5, size.y * 0.40), 26, UI.DIM, "c", 1); UI.text(self, str(ceili(left)), Vector2(size.x * 0.5, size.y * 0.40 + 92), 104, UI.ACC, "h", 1)
	if show_score or Input.is_physical_key_pressed(KEY_TAB): _board(Rect2(size.x * 0.5 - 430, 92, 860, size.y - 180))
	if Settings.web and not Settings.touch and not pc.captured and not pc.auto_pilot and not menu_open(): var hr := Rect2(size.x * 0.5 - 190, size.y * 0.5 - 34, 380, 68); UI.panel(self, hr, Color(0.04, 0.047, 0.055, 0.90), 10, UI.ACC); UI.text(self, "CLICK TO TAKE CONTROL", hr.get_center() + Vector2(0, 11), 32, UI.TXT, "cb", 1, false)
	if wheel: var c := ["ENEMY SPOTTED", "THANKS", "RELOADING", "SMOKE OUT"]; for i in 4: var r := Rect2(size.x - 330, 76 + i * 44, 170, 40); UI.panel(self, r); UI.text(self, c[i], r.get_center() + Vector2(0, 7), 20, UI.TXT, "c", 1)
	if pc.voice: # who is speaking
		var vy := 210.0; if pc.voice.talking: Icon.draw(self, "mic", Vector2(36, vy), 20, UI.ACC); UI.text(self, "TRANSMITTING", Vector2(52, vy + 7), 18, UI.ACC); vy += 26
		for id in pc.voice.speakers: if m.pawns.has(id): Icon.draw(self, "mic", Vector2(36, vy), 20, UI.FRIEND); UI.text(self, m.pawns[id].pname, Vector2(52, vy + 7), 18, UI.TXT); vy += 26
	if Settings.v.fps_show: UI.text(self, "%d FPS" % roundi(fps) + ("   %d ms" % me.ping if m.net else ""), Vector2(size.x * 0.5, size.y - 8), 15, UI.DIM, "cm", 1)
func _cross(me: Pawn) -> void:
	var c := size * 0.5; var g := me.spread() / pc.cam.fov * size.y; cross = lerpf(cross, g, 0.35); var a := (1.0 - me.ads) * (0.0 if me.sprinting or me.melee_t > 0.0 else 1.0); var col := Color(1, 1, 1, 0.92 * a); if pc.assist_t: col = Color(UI.FOE, 0.95 * a)
	if a < 0.02: return
	var L := 9.0; if me.stats().get("c", "") == "SG": draw_arc(c, cross, 0, TAU, 40, Color(0, 0, 0, 0.35 * a), 3.4, true); draw_arc(c, cross, 0, TAU, 40, col, 1.8, true); draw_circle(c, 1.7, col); return
	for d in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]: draw_line(c + d * (cross - 1), c + d * (cross + L + 1), Color(0, 0, 0, 0.4 * a), 4.0); draw_line(c + d * cross, c + d * (cross + L), col, 2.0)
	Icon.disc(self, c, 1.6, col)
func _hitmark() -> void:
	var c := size * 0.5; var k := hit_t / 0.30; var col: Color = [Color.WHITE, UI.GOLD, UI.FOE, Color(0.6, 0.85, 1.0)][hit_kind]; col.a = minf(1.0, k * 1.6); var i := 7.0 + (1.0 - minf(k, 1.0)) * 5.0 + (3.0 if hit_kind == 2 else 0.0); var o := i + (9.0 if hit_kind != 2 else 13.0)
	for d in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]: var n: Vector2 = d.normalized(); draw_line(c + n * i, c + n * o, Color(0, 0, 0, col.a * 0.5), 4.6, true); draw_line(c + n * i, c + n * o, col, 2.6, true)
func _dmg_arc(d: Array) -> void: var v: Vector3 = d[0] - pc.cam.global_position; var a := atan2(v.x, -v.z) + pc.yaw; var c := size * 0.5; var al := minf(1.0, d[1] * 1.4); var r := 118.0; draw_arc(c, r, a - PI / 2 - 0.30, a - PI / 2 + 0.30, 18, Color(UI.FOE, al * 0.85), 7.0, true); draw_arc(c, r + 6, a - PI / 2 - 0.16, a - PI / 2 + 0.16, 10, Color(1, 0.5, 0.4, al), 3.0, true)
func _icon_mark(p: Vector3, ic: String, lab: String, col: Color, prog := 0.0, pulse := false, sz := 21.0) -> void:
	var s := proj(p); var c := size * 0.5; var marg := 56.0
	if s == Vector2.INF or not Rect2(marg, marg, size.x - marg * 2, size.y - marg * 2).has_point(s):
		var v := pc.cam.global_basis.inverse() * (p - pc.cam.global_position)
		var d := Vector2(v.x, -v.y if v.z < 0 else absf(v.y) + 0.4).normalized()
		if v.z > 0: d = Vector2(v.x, absf(v.z)).normalized()
		var k := minf((size.x * 0.5 - marg) / maxf(absf(d.x), 0.001), (size.y * 0.5 - marg - 20) / maxf(absf(d.y), 0.001)); s = c + d * k
	var a := 0.95 if s.distance_to(c) > 90.0 else 0.42; Icon.draw(self, "dia", s, sz * 2.128, Color(col.r * 0.28, col.g * 0.28, col.b * 0.28, 0.72 * a)); Icon.draw(self, "diaring", s, sz * 2.128, Color(col, a * (0.6 + 0.4 * absf(sin(t * 5.0)) if pulse else 1.0)))
	if prog > 0.01: draw_arc(s, sz + 7, -PI / 2, -PI / 2 + TAU * prog, 32, Color(col, a), 3.5, true)
	if ic.length() == 1: _say(ic, s + Vector2(0, sz * 0.42), int(sz * 1.15), Color(1, 1, 1, a), "cx", 1, false)
	else: Icon.draw(self, ic, s, sz * 1.05, Color(1, 1, 1, a))
	_say(lab if lab != "" else "%dm" % roundi(p.distance_to(pc.cam.global_position)), s + Vector2(0, sz + 19), 16, Color(1, 1, 1, a * 0.85), "c", 1)
func _marks(me: Pawn) -> void:
	var tc := func(o: int) -> Color: return Color(0.88, 0.88, 0.86) if o < 0 else (UI.FRIEND if o == me.team else UI.FOE)
	for f in pub.get("flags", []): var pr: float = f[3] * (1.0 if me.team == 0 else -1.0); _icon_mark(f[1] + Vector3(0, 2.5, 0), f[0], "", tc.call(f[2]), absf(pr) if absf(pr) < 0.99 else 0.0, f[4])
	if pub.has("hill"): var h: Array = pub.hill; _icon_mark(h[0] + Vector3(0, 2.2, 0), "hill", UI.mmss(h[3]), UI.GOLD if h[2] else tc.call(h[1]), 0.0, h[2], 24)
	if pub.has("sites"):
		var b: Dictionary = pub.get("bomb", {}); if b.is_empty(): for s in pub.sites: _icon_mark(s[1] + Vector3(0, 2.0, 0), s[0], "", UI.FOE if pub.attack == me.team else UI.FRIEND)
		if b.size(): _icon_mark(b.p + Vector3(0, 0.9, 0), "bomb", UI.mmss(pub.clock), UI.FOE if pub.attack != me.team else UI.FRIEND, 0.0, true, 24)
		if pub.get("drop", Vector3.INF) != Vector3.INF and me.team == pub.attack: _icon_mark(pub.drop + Vector3(0, 0.8, 0), "bomb", "CHARGE", UI.GOLD)
	for id in m.nades: var n: Dictionary = m.nades[id]; var o: Pawn = m.pawns.get(n.owner); if n.kind in ["frag", "charge_s"] and o and (not ally(o) or o == me) and me.alive and me.global_position.distance_to(n.p) < 9.0: _icon_mark(n.p + Vector3(0, 0.35, 0), "grenade", "", UI.FOE if o != me else UI.GOLD, clampf(n.t / 3.2, 0, 1), true, 19)
	if m.mode.has_method("draw_marks"): m.mode.draw_marks(self)
## words over the picture wait until all shapes are down: each typeface is then bound once instead of once per name
var late := {}
func _say(s: String, at: Vector2, px: int, col := UI.TXT, f := "c", al := 0, shadow := true) -> void: late.get_or_add(f + str(px), []).append([s, at, px, col, f, al, shadow])
func _flush() -> void:
	for k in late: for q in late[k]: UI.text(self, q[0], q[1], q[2], q[3], q[4], q[5], q[6])
	late.clear()
func _tags(me: Pawn) -> void:
	if not Settings.v.names: return
	var o := pc.cam.global_position; var f := -pc.cam.global_basis.z
	for p in m.pawns.values():
		if p == me or not p.alive or p.net_hidden: continue
		var fr := ally(p); var hd: Vector3 = p.global_position + Vector3(0, p.eye + 0.42, 0); var v := hd - o; var l := v.length(); if not fr and (f.dot((p.global_position + Vector3(0, p.eye * .7, 0) - o).normalized()) < 0.9985 - 0.02 / maxf(l, 1.0) or l > 60.0 or not m.los(o, hd - Vector3(0, .3, 0), true)): continue
		var s := proj(hd); if s == Vector2.INF or s.x < -60.0 or s.x > size.x + 60.0 or s.y < -40.0 or s.y > size.y + 40.0 or (s.y < 62.0 and absf(s.x - size.x * 0.5) < 260.0): continue
		var a := clampf(1.3 - l / 60.0, 0.35, 0.95); var c := UI.FRIEND if fr else UI.FOE; _say(p.pname, s, 16, Color(c, a), "c", 1)
		if fr: Icon.draw(self, "tag", s + Vector2(0, 10), 12, Color(c, a))
		else: UI.bar(self, Rect2(s + Vector2(-22, 5), Vector2(44, 3)), p.hp / 100.0, c)
func _radar(me: Pawn) -> void:
	var R := 88.0; var c := Vector2(R + 22, R + 22); var span := 46.0 if m.mode.id != "br" else 130.0; var rot := pc.yaw if Settings.v.radar_rot else 0.0; var B: Array = m.map.info.bounds; var wspan := maxf(B[1][0] - B[0][0], B[1][2] - B[0][2]); var wc := Vector2((B[0][0] + B[1][0]) * 0.5, (B[0][2] + B[1][2]) * 0.5); var mp := Vector2(pc.cam.global_position.x, pc.cam.global_position.z)
	if mini: # rotated plate clipped to the dial
		var pts := PackedVector2Array(); var uvs := PackedVector2Array(); var cols := PackedColorArray([Color(1, 1, 1, 0.92)]); for i in 40: var d := Vector2.from_angle(i * TAU / 40.0); pts.append(c + d * R); var w := d.rotated(-rot) * span * 0.5 + mp; uvs.append((w - wc) / wspan + Vector2(0.5, 0.5))
		draw_polygon(pts, cols, uvs, mini)
	var tp := func(w: Vector3, clampit: bool) -> Vector2: var q := (Vector2(w.x, w.z) - mp).rotated(rot) / (span * 0.5) * R; return c + (q.limit_length(R - 7) if clampit else q)
	for i in 4: var d := Vector2(0, -1).rotated(i * PI / 2 + rot); _say(["N", "E", "S", "W"][i], c + d * (R - 9) + Vector2(0, 5), 14, Color(1, 1, 1, 0.55), "c", 1, false)
	for f in pub.get("flags", []): var q: Vector2 = tp.call(f[1], true); Icon.disc(self, q, 9, Color(0, 0, 0, 0.6)); _say(f[0], q + Vector2(0, 6), 17, Color(0.9, 0.9, 0.88) if f[2] < 0 else (UI.FRIEND if f[2] == me.team else UI.FOE), "cx", 1, false)
	if pub.has("hill"): Icon.draw(self, "hill", tp.call(pub.hill[0], true), 18, UI.GOLD)
	for s in pub.get("sites", []): var q: Vector2 = tp.call(s[1], true); Icon.disc(self, q, 9, Color(0, 0, 0, 0.6)); _say(s[0], q + Vector2(0, 6), 17, UI.GOLD, "cx", 1, false)
	var uavon: bool = (m.uav[me.team] > m.time) if m.mode.info.teams else m.uav_ffa.get(me.id, 0.0) > m.time; if uavon: var sw := fmod(t * 0.55, 1.0); draw_arc(c, R * sw, 0, TAU, 40, Color(UI.ACC, 0.5 * (1.0 - sw)), 2.0, true)
	for p in m.pawns.values():
		if p == me or not p.alive or p.net_hidden: continue
		var q: Vector2 = tp.call(p.global_position, false)
		if q.distance_to(c) > R - 4:
			if not (ally(p) and m.mode.info.teams): continue
			q = tp.call(p.global_position, true)
		if ally(p): draw_set_transform(q, rot - p.yaw); Icon.draw(self, "arrow", Vector2.ZERO, 20, UI.FRIEND)
		else:
			var seen: float = m.pings.get(p.id, -99.0)
			var a := clampf(1.0 - (m.time - seen) / 2.4, 0, 1)
			if uavon and not p.has("ghost"): a = maxf(a, 0.9)
			if a > 0.02: draw_set_transform(Vector2.ZERO); Icon.disc(self, q, 4.6, Color(UI.FOE, a)); Icon.disc(self, q, 8.1, Color(UI.FOE, a * 0.26))
	draw_set_transform(Vector2.ZERO); Icon.draw(self, "me", c, 20, UI.ACC); if m.mode.has_method("draw_radar"): m.mode.draw_radar(self, c, R, tp)
func _low(me: Pawn) -> void:
	var g := me.gun(); if g.is_empty(): return
	if g.mag == 0 and g.res == 0: UI.text(self, "NO AMMO", Vector2(size.x * 0.5, size.y * 0.60), 24, UI.FOE, "cb", 1)
	elif g.mag <= int(g.st.mag) * 0.28 and me.rel_t <= 0.0 and g.res > 0: UI.text(self, "RELOAD", Vector2(size.x * 0.5, size.y * 0.60), 24, Color(UI.TXT, 0.55 + 0.45 * sin(t * 8.0)), "cb", 1)
func _popups() -> void:
	var c := Vector2(size.x * 0.5, size.y * 0.615); var tot := 0; for p in pops: tot += p[1]
	if tot > 0: UI.text(self, "+%d" % tot, c + Vector2(-92, 0), 34, Color(UI.ACC, minf(1.0, (2.4 - pops[0][3]) * 2.0)), "cx", 2)
	for i in pops.size(): var p: Array = pops[i]; UI.text(self, p[0], c + Vector2(-78, i * 23 - 4), 20, Color(p[2], clampf((2.4 - p[3]) * 2.0, 0, 1) * (1.0 if i == 0 else 0.7)), "c")
	if medals.size(): var q: Array = medals[0]; var u: float = q[1]; var sc := 1.0 + 0.8 * pow(maxf(0.0, 1.0 - u * 6.0), 2.0); var a := minf(minf(1.0, u * 9.0), (1.25 - u) * 4.0); var p := Vector2(size.x * 0.5, size.y * (0.205 if big_t <= 0.0 else 0.43)); Icon.draw(self, "medal", p, 46 * sc, Color(UI.GOLD, a)); UI.text(self, q[0], p + Vector2(0, 48), int(27 * minf(sc, 1.3)), Color(UI.TXT, a), "hb", 1)
func _streaks() -> void:
	for i in pc.streaks.size(): var p := _streak_pos(i); draw_circle(p, 29, Color(UI.ACC, 0.16 + 0.10 * sin(t * 4.0))); draw_arc(p, 29, 0, TAU, 36, UI.ACC, 2.2, true); Icon.draw(self, {"uav": "uav", "strike": "strike", "sentry": "gunship"}[pc.streaks[i]], p, 34); if not Settings.touch: UI.text(self, str(5 + i), p + Vector2(0, 46), 16, UI.DIM, "c", 1)
	if m.me.alive and pc.streaks.is_empty() and m.mode.id != "br":
		var nx := ""
		for k in DB.STREAKS: if m.me.streak < DB.STREAKS[k].kills: nx = k; break
		if nx != "" and m.me.streak > 0: var need: int = DB.STREAKS[nx].kills; var p := _streak_pos(0); draw_arc(p, 24, 0, TAU, 36, Color(1, 1, 1, 0.15), 3.0, true); draw_arc(p, 24, -PI / 2, -PI / 2 + TAU * m.me.streak / float(need), 36, Color(UI.ACC, 0.8), 3.0, true); Icon.draw(self, {"uav": "uav", "strike": "strike", "sentry": "gunship"}[nx], p, 25, Color(1, 1, 1, 0.45))
func _use_ui(me: Pawn) -> void:
	var c := Vector2(size.x * 0.5, size.y * 0.76); UI.text(self, prompt if Settings.touch else prompt + "  [F]", c, 24, UI.TXT, "cb", 1); var u: Array = (m.mode.use if m.mode.get("use") != null else pub.get("use", {})).get(me.id, []) if m.mode.id == "snd" else []
	if u.size(): var k: float = u[1] / (4.0 if u[0] != "defuse" else 6.0); draw_rect(Rect2(c.x - 130, c.y + 14, 260, 9), Color(0, 0, 0, 0.6)); draw_rect(Rect2(c.x - 130, c.y + 14, 260 * k, 9), UI.ACC)
func _dead(_me: Pawn) -> void:
	death_btn.clear(); var c := size.x * 0.5; if m.mode.info.respawn <= 0.0 and pc.dead_t > 3.0:
		if pc.spect: UI.text(self, "SPECTATING  " + pc.spect.pname, Vector2(c, size.y - 60), 26, UI.TXT, "cb", 1)
		return
	if pc.dead_t < 0.35: return
	var y := size.y - 250.0; UI.panel(self, Rect2(c - 300, y, 600, 96), Color(0.045, 0.052, 0.06, 0.88), 10); if kill_name != "":
		UI.text(self, "ELIMINATED BY", Vector2(c - 278, y + 30), 17, UI.DIM)
		UI.text(self, kill_name, Vector2(c - 278, y + 70), 40, UI.FOE, "hb")
		var ic := wicon(kill_wid)
		if ic: draw_texture_rect(ic, Rect2(c + 96, y + 8, 180, 67.5), false)
		UI.text(self, wname(kill_wid), Vector2(c + 278, y + 86), 17, UI.DIM, "c", 2); if pc.killer: UI.bar(self, Rect2(c - 278, y + 80, 180, 4), pc.killer.hp / 100.0, UI.FOE)
	else: UI.text(self, "YOU DIED", Vector2(c, y + 62), 44, UI.FOE, "hb", 1)
	var w: float = m.mode.waiting.get(m.me.id, m.time) - m.time if m.authority else maxf(0.0, float(m.mode.info.respawn) - pc.dead_t); UI.text(self, "REDEPLOY IN %.1f" % maxf(0.0, w), Vector2(c, y + 130), 26, UI.TXT, "cb", 1); var n: int = Profile.d.loadouts.size()
	for i in n:
		var r := Rect2(c - n * 74.0 + i * 148, y + 148, 140, 62)
		var sel: bool = i == int(Profile.d.sel)
		UI.panel(self, r, Color(UI.ACC, 0.18) if sel else Color(0.05, 0.058, 0.066, 0.85), 7, UI.ACC if sel else UI.LINE)
		UI.text(self, Profile.d.loadouts[i].name, r.position + Vector2(10, 20), 16, UI.TXT if sel else UI.DIM, "c", 0, false)
		var ic := wicon(Profile.d.loadouts[i].primary.id)
		if ic: draw_texture_rect(ic, Rect2(r.position + Vector2(18, 22), Vector2(104, 39)), false, Color(1, 1, 1, 1.0 if sel else 0.6))
		death_btn.append([r, i])
func _board(r: Rect2) -> void:
	UI.panel(self, r, Color(0.04, 0.047, 0.055, 0.93), 14); var teams: int = m.mode.info.teams; var cols := teams if teams == 2 else 1; var y0 := r.position.y + 74; UI.text(self, "%s   %s" % [DB.MODES[m.mode.id].n.to_upper(), DB.MAPS[m.cfg.map].n], r.position + Vector2(26, 44), 30, UI.TXT, "hb", 0, false)
	for c in cols:
		var x := r.position.x + 20 + c * (r.size.x - 40) / cols; var w := (r.size.x - 40) / cols - (10 if cols == 2 else 0); var list := m.pawns.values().filter(func(p: Pawn) -> bool: return cols == 1 or p.team == (m.me.team if c == 0 else 1 - m.me.team)); list.sort_custom(func(a: Pawn, b: Pawn) -> bool: return a.score > b.score); var col := UI.FRIEND if c == 0 and cols == 2 else (UI.FOE if cols == 2 else UI.ACC); draw_rect(Rect2(x, y0, w, 26), Color(col, 0.16)); draw_rect(Rect2(x, y0, 4, 26), col); UI.text(self, "OPERATOR", Vector2(x + 14, y0 + 19), 16, UI.DIM, "c", 0, false); var hx := [w - 170, w - 126, w - 82, w - 26]; for i in 4: UI.text(self, ["K", "D", "A", "SCORE"][i], Vector2(x + hx[i], y0 + 19), 16, UI.DIM, "c", 1, false)
		var h := minf(40.0, (r.end.y - y0 - 40) / maxi(1, mini(list.size(), 16)))
		for i in mini(list.size(), 16):
			var p: Pawn = list[i]
			var y := y0 + 30 + i * h
			if p == m.me: draw_rect(Rect2(x, y, w, h - 3), Color(UI.ACC, 0.13))
			elif i % 2 == 0: draw_rect(Rect2(x, y, w, h - 3), Color(1, 1, 1, 0.03))
			var a := 1.0 if p.alive else 0.45; UI.text(self, p.pname, Vector2(x + 14, y + h * 0.62), 20, Color(UI.ACC if p == m.me else UI.TXT, a), "c", 0, false); var vals := [p.kills, p.deaths, p.assists, p.score]; for j in 4: UI.text(self, str(vals[j]), Vector2(x + hx[j], y + h * 0.62), 20, Color(UI.TXT, a), "cb", 1, false)
func _draw_result() -> void:
	var c := size * 0.5; var u := minf(1.0, res_t / 0.5); draw_rect(Rect2(Vector2.ZERO, size), Color(0.03, 0.036, 0.043, 0.72 * u)); var col := UI.GOLD if res.win else UI.TXT; var s := "DRAW" if res.draw else ("VICTORY" if res.win else "DEFEAT"); if res.mode == "br": s = "LAST ONE STANDING" if res.win else "PLACED #%d" % res.place
	var up := smoothstep(1.2, 1.9, res_t); var y := lerpf(c.y, 116.0, up); var k := 1.0 + 0.5 * pow(1.0 - u, 3); UI.text(self, s, Vector2(c.x, y), int(lerpf(124.0, 78.0, up) * k), Color(col, u), "h", 1); if up <= 0.0: return
	if res.bright != "": UI.text(self, res.bright, Vector2(c.x, 152), 26, Color(UI.ACC, up), "cb", 1)
	var a := up; var x := c.x - 470; var yy := 170.0; UI.panel(self, Rect2(x, yy, 455, size.y - yy - 96), Color(0.055, 0.064, 0.073, 0.94 * a), 12); UI.text(self, "COMBAT RECORD", Vector2(x + 24, yy + 40), 24, Color(UI.DIM, a), "c", 0, false); var rows := [["ELIMINATIONS", res.kills], ["DEATHS", res.deaths], ["ASSISTS", res.assists], ["HEADSHOTS", res.heads], ["ACCURACY", "%d%%" % roundi(100.0 * res.hits / maxf(1.0, res.shots))], ["BEST STREAK", res.streak], ["OBJECTIVES", res.caps], ["SCORE", UI.num(res.score)]]
	for i in rows.size(): var q := yy + 74 + i * minf(38.0, (size.y - yy - 200) / 8.0); draw_line(Vector2(x + 24, q + 10), Vector2(x + 431, q + 10), Color(1, 1, 1, 0.06 * a)); UI.text(self, rows[i][0], Vector2(x + 24, q), 20, Color(UI.DIM, a), "cm", 0, false); UI.text(self, str(rows[i][1]), Vector2(x + 431, q), 24, Color(UI.TXT, a), "cb", 2, false)
	x = c.x + 15; UI.panel(self, Rect2(x, yy, 455, size.y - yy - 96), Color(0.055, 0.064, 0.073, 0.94 * a), 12); if summary.size():
		var pr := smoothstep(2.0, 3.6, res_t); UI.text(self, "PROGRESS", Vector2(x + 24, yy + 40), 24, Color(UI.DIM, a), "c", 0, false); var xw := UI.text(self, "+%s XP" % UI.num(int(summary.xp * pr)), Vector2(x + 24, yy + 92), 46, Color(UI.ACC, a), "cx", 0, false); if summary.get("boost", false): UI.text(self, "DOUBLE", Vector2(x + 34 + xw, yy + 90), 20, Color(UI.ACC, a * 0.8), "cb", 0, false)
		Icon.draw(self, "coin", Vector2(x + 330, yy + 77), 26, UI.GOLD); UI.text(self, "+%d" % int(summary.cr * pr), Vector2(x + 350, yy + 88), 32, Color(UI.GOLD, a), "cb", 0, false); var need := float(DB.xp_for(Profile.d.level)); UI.text(self, "LEVEL %d" % Profile.d.level, Vector2(x + 24, yy + 128), 20, UI.TXT, "c", 0, false); UI.text(self, "%s / %s" % [UI.num(Profile.d.xp), UI.num(int(need))], Vector2(x + 431, yy + 128), 17, UI.DIM, "cm", 2, false); UI.bar(self, Rect2(x + 24, yy + 136, 407, 8), Profile.d.xp / need * pr, UI.ACC)
		if summary.rank != 0: var ri := Profile.rank_info(); UI.text(self, "%s %s   %s%d" % [ri.name.to_upper(), "I".repeat(ri.div) if ri.div < 4 else "IV", "+" if summary.rank > 0 else "", summary.rank], Vector2(x + 24, yy + 176), 24, UI.FRIEND, "cb", 0, false)
		elif summary.get("wait", false): UI.text(self, "RANK POINTS BEING CONFIRMED", Vector2(x + 24, yy + 176), 20, UI.DIM, "c", 0, false)
		var ly := yy + 206; for i in mini(summary.list.size(), 7):
			if res_t < 2.6 + i * 0.35: break
			var e: Dictionary = summary.list[i]; var tx := ""; var ic := "star"; match e.t:
				"level": tx = "LEVEL %d%s" % [e.n, "  -  " + ", ".join(e.u) if e.u.size() else ""]; ic = "chevron"
				"wpn": tx = "%s LV %d%s" % [DB.W[e.id].n, e.n, "  -  " + ", ".join(e.u) if e.u.size() else ""]; ic = "rifle"
				"challenge": tx = e.n + "  +%d XP" % e.xp; ic = "check"
				"ach": tx = "ACHIEVEMENT  %s  +%d" % [e.n, e.g]; ic = "trophy"
				"rank": tx = "%s REACHED   %s" % [String(e.n).to_upper(), e.s]; ic = "trophy"
			if ly > size.y - 130: break
			Icon.draw(self, ic, Vector2(x + 36, ly - 6), 20, UI.ACC); UI.text(self, tx.left(52), Vector2(x + 56, ly), 18, UI.TXT, "c", 0, false); ly += 29
	var br := Rect2(c.x - 130, size.y - 78, 260, 56); UI.panel(self, br, UI.ACC if res_t > 2.0 else Color(UI.ACC, 0.3), 9, Color(0, 0, 0, 0)); UI.text(self, "CONTINUE", br.get_center() + Vector2(0, 10), 28, Color(0.05, 0.06, 0.05), "cx", 1, false)
func _input(e: InputEvent) -> void:
	if res.size() and res_t > 1.6 and ((e is InputEventScreenTouch and e.pressed) or (e is InputEventMouseButton and e.pressed) or (e is InputEventKey and e.pressed) or (e is InputEventJoypadButton and e.pressed)):
		if e is InputEventScreenTouch or e is InputEventMouseButton: if not Rect2(size.x * 0.5 - 170, size.y - 100, 340, 100).has_point(e.position): return
		set_process_input(false); Sfx.ui("ui/tap"); Game.goto_menu()
	elif not m.me.alive and e is InputEventMouseButton and e.pressed: tap(e.position)
