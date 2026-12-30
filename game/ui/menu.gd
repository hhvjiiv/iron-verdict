class_name Menu
extends Im
## Main menu shell: navigation, lobby, mode selection and matchmaking. Other screens live in ui/screens.
const TABS := [["home", "LOBBY"], ["loadout", "LOADOUT"], ["ops", "OPERATORS"], ["pass", "BATTLE PASS"], ["store", "STORE"], ["career", "CAREER"]]
var stage: Stage; var scr := "home"; var ent := 0.0; var S := {}; var toasts: Array = []; var find_t := -1.0; var find_msg := ""; var maptex := {}; var gt := {}; var edit: LineEdit; var edit_cb: Callable; var pop: Array = []; var pop_t := 0.0; var layout_ed: Control
func _ready() -> void:
	super(); var scripts := {"loadout": "loadout", "ops": "operators", "pass": "battle_pass", "store": "store", "career": "career", "set": "options", "social": "social"}; for k in scripts: S[k] = load("res://ui/screens/%s.gd" % scripts[k]).new()
	stage = Stage.new(); get_parent().add_child.call_deferred(stage); Sfx.play_music("menu", -4.0); Input.mouse_mode = Input.MOUSE_MODE_VISIBLE; Profile.roll_challenges(); if not Online.notice.is_connected(toast): Online.notice.connect(toast)
	if Online.parting != "": popup.call_deferred([["info", "MATCH ENDED EARLY", Online.parting]]); Online.parting = ""
	Online.match_ready.connect(_matched); Online.open(); if Game.last_result.size(): Game.last_result = {}
	if not Game.args.has("nopop") and Profile.d.get("daily_seen", 0) != Profile.d.daily.day and Profile.d.login > 0: Profile.d["daily_seen"] = Profile.d.daily.day; var c := mini(int(Profile.d.streak_days), 7) * 100; Profile.d.credits += c; Profile.save(); popup([["coin", "DAILY LOGIN", "Day %d streak    +%d credits" % [Profile.d.streak_days, c]]])
	if Game.args.has("screen"): go.call_deferred(Game.args.screen)
	if Game.args.has("sub"): st["sub"] = Game.args.sub
	if Game.args.has("queue") and not Game.has_meta("queued"): Game.set_meta("queued", true); _auto_queue()
func _exit_tree() -> void:
	if Online.match_ready.is_connected(_matched): Online.match_ready.disconnect(_matched)
	if Online.notice.is_connected(toast): Online.notice.disconnect(toast)
	if is_instance_valid(stage): stage.queue_free()
func _auto_queue() -> void:
	## unattended network tests
	await get_tree().create_timer(1.0).timeout; Profile.d.play = {"queue": "ranked" if Game.args.has("ranked") else "quick", "mode": Game.args.queue, "map": Game.args.get("map", "auto"), "diff": "regular"}; play()
func toast(s: String) -> void: toasts.append([s, 0.0])
## the first press on PLAY offers a minute of practice, once
var offer := false
func _new_here() -> bool: return int(Profile.d.stats.matches) == 0 and not Profile.d.get("coached", false) and Online.party.is_empty() and Packs.available("proving") and not Game.args.has("nopop") and not Game.args.has("queue")
func _offer() -> void:
	layer_ = "offer"; modal = "offer"; rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.026, 0.032, 0.84)); var r := Rect2(size.x * 0.5 - 310, size.y * 0.5 - 120, 620, 240); box(r, Color(0.08, 0.092, 0.105, 0.98), 14, Color(UI.ACC, 0.5))
	tx("FIRST TIME HERE?", Vector2(size.x * 0.5, r.position.y + 64), 42, UI.TXT, "hb", 1); tx("A short warm-up on the firing range before your first match.", Vector2(size.x * 0.5, r.position.y + 104), 21, UI.DIM, "b", 1)
	var a := btn("of.yes", Rect2(r.position.x + 26, r.end.y - 88, 278, 62), "PRACTICE FIRST", true, "target", 25); var b := btn("of.no", Rect2(r.end.x - 304, r.end.y - 88, 278, 62), "SKIP AND PLAY", false, "play", 25); layer_ = ""
	if not a and not b: return
	offer = false; modal = ""; Profile.d["coached"] = true; Profile.save()
	if a: Game.start({"mode": "range", "map": "proving", "warmup": 0.5, "coach": true})
	else: play()
func popup(rows: Array) -> void: pop = rows; pop_t = 0.0; Sfx.ui("ui/levelup")
func go(s: String) -> void:
	if s == scr: return
	if S.has(scr) and S[scr].has_method("leave"): S[scr].leave(self)
	scr = s; ent = 0.0; Sfx.ui("ui/whoosh", -12.0); if S.has(s) and S[s].has_method("enter"): S[s].enter(self)
	if st.has("sub"): S.loadout.mode = st.sub; S.career.tab = int(st.sub); S.social.tab = int(st.sub); st.erase("sub")
func on_back() -> void:
	if edit: _edit_done(false); return
	if pop.size(): pop = []; return
	if offer: offer = false; modal = ""; return
	if find_t >= 0.0: _cancel(); return
	if S.has(scr) and S[scr].has_method("back") and S[scr].back(self): return
	if scr != "home": go("home")
func gun_tex(id: String) -> Texture2D:
	if not gt.has(id): var f := "res://ui/wpn/%s.png" % {"charge_s": "charge", "knife": "blade"}.get(id, id); gt[id] = load(f) if ResourceLoader.exists(f) else null
	return gt[id]
func op_tex(id: String) -> Texture2D:
	if not maptex.has("op:" + id): var f := "res://ui/ops/%s.png" % id; maptex["op:" + id] = load(f) if ResourceLoader.exists(f) else null
	return maptex["op:" + id]
func map_tex(id: String) -> Texture2D:
	if not maptex.has(id): var f := "res://ui/maps/%s.jpg" % id; maptex[id] = load(f) if ResourceLoader.exists(f) else null
	return maptex[id]
## native text field for names and codes
func ask(title: String, text: String, maxl: int, cb: Callable) -> void:
	edit_cb = cb; if Settings.web and Settings.touch: typing = {"title": title, "text": text, "max": maxl, "code": title == "Room code", "caps": true}; modal = "edit"; return
	edit = LineEdit.new(); edit.z_index = 2; edit.text = text; edit.max_length = maxl; edit.placeholder_text = title; edit.position = Vector2(size.x * 0.5 - 220, size.y * 0.30); edit.size = Vector2(440, 62); edit.alignment = HORIZONTAL_ALIGNMENT_CENTER; edit.add_theme_font_override("font", UI.font("cb")); edit.add_theme_font_size_override("font_size", 32); add_child(edit); edit.grab_focus(); edit.select_all(); edit_cb = cb; edit.text_submitted.connect(func(_s: String) -> void: _edit_done(true)); modal = "edit"
## phone browsers open their own keyboard only in the instant of a touch, which a game cannot promise, so it brings its own
var typing := {}
const KEYS := ["1234567890", "QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
func _keyboard() -> void:
	layer_ = "edit"; rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.026, 0.032, 0.90)); var w := minf(size.x - 140.0, 1180.0); var x := (size.x - w) * 0.5; var kw := w / 10.0; var kh := 84.0; var y := size.y - kh * 5.0 - 26.0; var s: String = typing.text; var full := s.length() >= int(typing.max)
	tx(String(typing.title).to_upper(), Vector2(size.x * 0.5, 46), 24, UI.DIM, "c", 1); box(Rect2(size.x * 0.5 - 320, 62, 640, 78), Color(0.06, 0.07, 0.08, 0.96), 10, UI.ACC)
	var shown := s if s.length() < 32 else "..." + s.right(30); tx(shown + ("|" if fmod(t, 1.0) < 0.55 else " "), Vector2(size.x * 0.5, 116), 44, UI.TXT, "cb", 1)
	for r in 4:
		var row: String = KEYS[r]; var x0 := x + (w - row.length() * kw) * 0.5
		for i in row.length():
			var k := row[i] if typing.caps or r == 0 else row[i].to_lower()
			if btn("kb%d.%d" % [r, i], Rect2(x0 + i * kw + 4, y + r * kh + 4, kw - 8, kh - 8), k, false, "", 38, not full): typing.text = s + k
	var last: Array = [["CANCEL", 2.0], ["CLEAR", 1.6]]; if not typing.code: last.append_array([["abc" if typing.caps else "ABC", 1.1], ["#", 0.7], ["-", 0.7], [".", 0.7], [":", 0.7], ["/", 0.7]])
	last.append_array([["DELETE", 1.8], ["OK", 2.0]]); var sum := 0.0; for q in last: sum += q[1]
	var at := x; var ky := y + 4 * kh + 8
	for q in last:
		var l: String = q[0]; var kr := Rect2(at + 4, ky, w * float(q[1]) / sum - 8, kh - 8); at += w * float(q[1]) / sum
		if btn("kbx." + l, kr, l, l == "OK", "", 30, s.strip_edges() != "" if l == "OK" else true):
			match l:
				"OK": _edit_done(true); return
				"CANCEL": _edit_done(false); return
				"CLEAR": typing.text = ""
				"DELETE": typing.text = s.left(-1)
				"abc", "ABC": typing.caps = not typing.caps
				_: if not full: typing.text = s + l
func _edit_done(ok: bool) -> void:
	if edit == null and typing.is_empty(): return
	var s: String = typing.text if typing.size() else edit.text; typing = {}; if edit: edit.queue_free(); edit = null
	modal = ""; if ok and s.strip_edges() != "": edit_cb.call(s.strip_edges())
func ui() -> void:
	ent = minf(1.0, ent + dt * 3.2); var e := 1.0 - pow(1.0 - ent, 3.0); alpha = e
	if stage: stage.view = {"home": "home", "modes": "wide", "loadout": "gun", "ops": "op", "pass": "career", "store": "career", "career": "career", "set": "career", "social": "wide"}.get(scr, "home"); if scr != "loadout": stage.show_gun({})
	fade_y(Rect2(0, 0, size.x, 150), Color(0.02, 0.025, 0.03, 0.80), Color(0.02, 0.025, 0.03, 0.0)); fade_y(Rect2(0, size.y - 200, size.x, 200), Color(0.02, 0.025, 0.03, 0.0), Color(0.02, 0.025, 0.03, 0.78)); if scr in ["pass", "store", "career", "set", "social", "modes"]: rect(Rect2(0, 0, size.x, size.y), Color(0.03, 0.036, 0.043, 0.66))
	if scr in ["home", "loadout", "ops"] and pressed and find_t < 0.0 and pop.is_empty(): st["drag3d"] = 1.0 if Rect2(size.x * 0.30, 90, size.x * 0.40, size.y - 230).has_point(press_at) else 0.0
	if down and st.get("drag3d", 0.0) > 0.5 and stage: stage.drag(ptr - st.get("dp", ptr))
	st["dp"] = ptr; _top(); var body := Rect2(44, 92 + (1.0 - e) * 26.0, size.x - 88, size.y - 92 - 34)
	match scr:
		"home": _home(body)
		"modes": _modes(body)
		_: if S.has(scr): S[scr].draw(self, body)
	alpha = 1.0; over(_above)
func _above() -> void:
	if find_t >= 0.0: _finding()
	if pop.size(): _popup()
	if offer: _offer()
	if typing.size(): _keyboard(); layer_ = ""
	if edit:
		rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.025, 0.03, 0.82))
		box(Rect2(size.x * 0.5 - 256, size.y * 0.30 - 66, 512, 232), Color(0.08, 0.092, 0.105, 0.98), 14, Color(UI.ACC, 0.5)); layer_ = "edit"
		tx(edit.placeholder_text.to_upper(), Vector2(size.x * 0.5, size.y * 0.30 - 18), 22, UI.DIM, "c", 1)
		if btn("ed.ok", Rect2(size.x * 0.5 + 6, size.y * 0.30 + 80, 214, 54), "CONFIRM", true, "check"): _edit_done(true)
		if edit and btn("ed.no", Rect2(size.x * 0.5 - 220, size.y * 0.30 + 80, 214, 54), "CANCEL"): _edit_done(false)
		layer_ = ""
	for i in range(toasts.size() - 1, -1, -1): toasts[i][1] += dt; if toasts[i][1] > 3.4: toasts.remove_at(i)
	for i in toasts.size(): var a := minf(minf(1.0, toasts[i][1] * 5.0), (3.4 - toasts[i][1]) * 3.0); var s: String = toasts[i][0]; var w := UI.font("c").get_string_size(s, 0, -1, 22).x + 56; alpha = clampf(a, 0, 1); var r := Rect2(size.x * 0.5 - w * 0.5, 84 + i * 54, w, 44); box(r, Color(0.07, 0.08, 0.09, 0.96), 7, Color(UI.ACC, 0.5)); tx(s, r.get_center() + Vector2(0, 8), 22, UI.TXT, "c", 1); alpha = 1.0
func _top() -> void:
	var a := alpha; alpha = 1.0; tx("IRON", Vector2(44, 50), 38, UI.TXT, "h"); var w := UI.font("h").get_string_size("IRON", 0, -1, 38).x; tx("VERDICT", Vector2(44 + w + 9, 50), 38, UI.ACC, "h"); var x := 320.0; var P := Profile.d
	for t_ in TABS:
		var tw := UI.font("cb").get_string_size(t_[1], 0, -1, 23).x; var r := Rect2(x - 14, 14, tw + 28, 54); if hit("nav." + t_[0], r): go(t_[0])
		var u := ease_("nv." + t_[0], 1.0 if scr == t_[0] or (scr == "modes" and t_[0] == "home") else 0.0); tx(t_[1], Vector2(x, 48), 23, UI.DIM.lerp(UI.TXT, maxf(u, h("nav." + t_[0]))), "cb"); if u > 0.02: rect(Rect2(x, 60, tw * u, 4), UI.ACC)
		if t_[0] == "pass" and S["pass"].claimable() > 0: disc(Vector2(x + tw + 9, 30), 5, UI.ACC)
		x += tw + 34
	x = size.x - 44; for q in [["set", "gear"], ["social", "users"]]:
		var r := Rect2(x - 46, 16, 46, 46); if hit("nav." + q[0], r): go(q[0])
		box(r, Color(0.13, 0.148, 0.165, 0.9).lerp(UI.ACC, 0.25 * h("nav." + q[0]) + (0.4 if scr == q[0] else 0.0)), 7); ico(q[1], r.get_center(), 26); if q[0] == "social": disc(r.position + Vector2(40, 7), 5, {"on": Color(0.35, 0.95, 0.45), "connecting": UI.GOLD}.get(Online.state, Color(0.5, 0.5, 0.5))); if Online.invites.size() + Online.requests.size() > 0: disc(r.position + Vector2(5, 7), 6, UI.FOE)
		x -= 56
	x -= 8; for q in [["gold", P.gold, UI.GOLD], ["coin", P.credits, UI.TXT]]: var s := UI.num(int(q[1])); var tw := UI.font("cb").get_string_size(s, 0, -1, 24).x; tx(s, Vector2(x, 48), 24, q[2], "cb", 2); ico(q[0], Vector2(x - tw - 20, 40), 22, UI.GOLD if q[0] == "gold" else Color(0.75, 0.80, 0.84)); x -= tw + 62
	alpha = a
# ---- lobby ------------------------------------------------------------------------------------
func level_badge(c: Vector2, r: float, lv: int) -> void:
	var p := PackedVector2Array(); for i in 6: var a := i * TAU / 6.0 + PI / 6.0; p.append(c + Vector2(cos(a), sin(a)) * r)
	cv.draw_colored_polygon(p, Color(0.07, 0.08, 0.09, 0.95 * alpha)); p.append(p[0]); cv.draw_polyline(p, Color(UI.ACC, alpha), 2.5, true); tx(str(lv), c + Vector2(0, r * 0.38), int(r * 1.0), UI.TXT, "cx", 1)
func rank_badge(c: Vector2, r: float, tier: int, a := 1.0) -> void:
	var col: Color = [Color(.55, .57, .58), Color(.72, .45, .26), Color(.74, .78, .82), Color(1.0, .78, .30), Color(.45, .85, .82), Color(.45, .65, 1.0), Color(.80, .45, 1.0), Color(1.0, .30, .24)][tier]
	col.a = a * alpha
	var s := func(q: Array) -> PackedVector2Array: return PackedVector2Array(q.map(func(v: Array) -> Vector2: return c + Vector2(v[0], v[1]) * r))
	cv.draw_colored_polygon(s.call([[-.8, -.8], [0, -1.05], [.8, -.8], [.72, .25], [0, 1.0], [-.72, .25]]), Color(col.r * .30, col.g * .30, col.b * .30, col.a)); var ol: PackedVector2Array = s.call([[-.8, -.8], [0, -1.05], [.8, -.8], [.72, .25], [0, 1.0], [-.72, .25], [-.8, -.8]]); cv.draw_polyline(ol, col, maxf(2.0, r * 0.09), true); for i in 1 + tier % 4: var y := -.42 + i * .26; cv.draw_polyline(s.call([[-.42, y], [0, y + .24], [.42, y]]), col, maxf(2.0, r * 0.12), true)
func _home(b: Rect2) -> void:
	var P := Profile.d; var x := b.position.x; var y := b.position.y; var r := Rect2(x, y, 372, 116); if hit("h.card", r): go("career")
	box(r, Color(0.06, 0.07, 0.08, 0.86).lerp(Color(0.12, 0.135, 0.15, 0.9), h("h.card")), 10); level_badge(Vector2(x + 54, y + 58), 38, P.level); tx(P.name, Vector2(x + 108, y + 44), 31, UI.TXT, "cb"); var need := DB.xp_for(P.level); prog(Rect2(x + 108, y + 56, 246, 6), P.xp / float(need)); tx("%s / %s XP" % [UI.num(P.xp), UI.num(need)], Vector2(x + 354, y + 82), 16, UI.DIM, "cm", 2); var ri := Profile.rank_info(); rank_badge(Vector2(x + 120, y + 88), 12, ri.tier); tx(ri.name.to_upper() + ("  " + ["", "I", "II", "III", "IV"][ri.div] if ri.div else ""), Vector2(x + 140, y + 95), 18, UI.DIM); if int(P.boost) > 0: tx("2X XP  %d LEFT" % int(P.boost), Vector2(x + 354, y + 40), 18, UI.ACC, "cb", 2)
	y += 128; var L: Array = P.daily.list; r = Rect2(x, y, 372, 44 + L.size() * 60); box(r, Color(0.06, 0.07, 0.08, 0.82), 10); tx("DAILY ORDERS", Vector2(x + 18, y + 31), 21, UI.DIM); var left := int(86400 - fmod(Time.get_unix_time_from_system() + float(Time.get_time_zone_from_system().bias) * 60.0, 86400.0)); tx("%dH %02dM" % [left / 3600, (left / 60) % 60], Vector2(x + 354, y + 31), 18, UI.DIM, "cm", 2)
	for i in L.size():
		var c: Dictionary = L[i]
		var cy := y + 44 + i * 60
		line(Vector2(x + 18, cy), Vector2(x + 354, cy))
		tx(c.t, Vector2(x + 18, cy + 26), 20, UI.DIM if c.done else UI.TXT)
		prog(Rect2(x + 18, cy + 38, 256, 5), c.p / float(c.n))
		tx("%d/%d" % [c.p, c.n], Vector2(x + 284, cy + 44), 17, UI.DIM, "cm")
		if c.done: ico("check", Vector2(x + 340, cy + 24), 24, UI.ACC)
		else: tx("+%d" % c.xp, Vector2(x + 354, cy + 26), 18, UI.ACC, "cb", 2)
	y += r.size.y + 12; r = Rect2(x, y, 372, 84); if r.end.y < size.y - 24:
		if hit("h.pass", r): go("pass")
		box(r, Color(0.06, 0.07, 0.08, 0.82).lerp(Color(0.12, 0.135, 0.15, 0.9), h("h.pass")), 10); var pl := Profile.pass_level(); ico("ticket", Vector2(x + 42, y + 42), 40, UI.ACC); tx("SEASON 1  /  FIRST SENTENCE", Vector2(x + 82, y + 34), 20, UI.TXT, "cb"); prog(Rect2(x + 82, y + 46, 230, 6), fmod(P.pass_xp, 2400.0) / 2400.0 if pl < 50 else 1.0); tx("TIER %d" % pl, Vector2(x + 82, y + 72), 17, UI.DIM); var n: int = S["pass"].claimable(); if n: tx("%d TO CLAIM" % n, Vector2(x + 354, y + 72), 17, UI.ACC, "cb", 2)
	# play column
	var pw := 420.0; x = b.end.x - pw; y = b.position.y; var q: Dictionary = P.play; var M: Dictionary = DB.MODES[q.mode if q.queue != "range" else "range"]; r = Rect2(x, y, pw, 244); if hit("h.mode", r): go("modes")
	var mp: String = q.map if q.map != "auto" else "kasir"; box(r, Color(0.05, 0.06, 0.07, 1), 10); cover(map_tex(mp), r.grow(-2), Color(0.86, 0.86, 0.86).lerp(Color.WHITE, h("h.mode")), 1.0 + 0.04 * h("h.mode")); fade_y(Rect2(r.position + Vector2(2, 96), Vector2(pw - 4, 146)), Color(0.03, 0.036, 0.043, 0.0), Color(0.03, 0.036, 0.043, 0.95)); tx({"quick": "QUICK MATCH", "ranked": "RANKED", "practice": "PRACTICE  /  " + DB.DIFF[q.diff].n.to_upper(), "range": "TRAINING"}[q.queue], Vector2(x + 22, y + 164), 19, UI.ACC); tx(M.n.to_upper(), Vector2(x + 20, y + 206), 44, UI.TXT, "hb"); tx(DB.MAPS[q.map].n if q.map != "auto" else "ANY MAP", Vector2(x + 22, y + 230), 18, UI.DIM); box(Rect2(r.end.x - 124, y + 14, 110, 36), Color(0.05, 0.06, 0.07, 0.85), 6); tx("CHANGE", Vector2(r.end.x - 69, y + 40), 21, UI.TXT, "cb", 1)
	y += 256; var pr_ := Rect2(x, y, pw, 92); var pulse := 0.5 + 0.5 * sin(t * 2.4); if hit("h.play", pr_, "ui/match"): play()
	box(pr_.grow(3.0 + 2.0 * pulse), Color(UI.ACC, 0.10 + 0.10 * pulse), 12, Color(0, 0, 0, 0)); box(pr_.grow(-2.0 * pr("h.play")), UI.ACC.lerp(Color(0.95, 1.0, 0.7), h("h.play") * 0.7), 11, Color(0, 0, 0, 0)); tx("PLAY", pr_.get_center() + Vector2(0, 25), 70, Color(0.06, 0.075, 0.03), "h", 1); y += 104
	if btn("h.priv", Rect2(x, y, pw * 0.5 - 5, 54), "PRIVATE MATCH", false, "lock", 21): S.social.tab = 2; go("social")
	if btn("h.range", Rect2(x + pw * 0.5 + 5, y, pw * 0.5 - 5, 54), "FIRING RANGE", false, "target", 21): Game.start({"mode": "range", "map": "proving" if Packs.available("proving") else "kasir", "warmup": 0.5})
	y += 66; if y + 60 < size.y - 20: _party(Rect2(x, y, pw, 60))
	tx({"on": "%d OPERATORS ONLINE   %d MS" % [Online.players, Online.ping], "connecting": "CONTACTING MATCHMAKING", "off": "OFFLINE   AI OPERATORS FILL EVERY MATCH"}[Online.state], Vector2(size.x * 0.5, size.y - 24), 17, UI.DIM, "cm", 1); var lb := size.x * 0.5; tx(Outfit.OPERATORS[P.op].title, Vector2(lb, size.y - 64), 34, UI.TXT, "hb", 1); tx(Outfit.OPERATORS[P.op].faction.to_upper(), Vector2(lb, size.y - 44), 17, UI.DIM, "cm", 1)
func _party(r: Rect2) -> void:
	var mem: Array = Online.party.get("members", []); var oth := mem.filter(func(m: Dictionary) -> bool: return m.uid != Profile.d.uid); if stage: stage.set_mates(oth.slice(0, 3))
	for i in 4:
		var q := Rect2(r.position.x + i * (r.size.x + 10) / 4.0, r.position.y, (r.size.x + 10) / 4.0 - 10, r.size.y); var id := "h.p%d" % i; var on := i == 0 or i - 1 < oth.size(); if hit(id, q): go("social")
		box(q, Color(0.10, 0.115, 0.13, 0.85) if on else Color(0.05, 0.06, 0.07, 0.6 + 0.3 * h(id)), 7, Color(UI.FRIEND, 0.6) if on else UI.LINE)
		if on: var nm: String = Profile.d.name if i == 0 else oth[i - 1].name; tx(nm.left(10), q.get_center() + Vector2(0, -2), 18, UI.TXT, "cb", 1); tx("LEADER" if (Online.party.get("leader", Profile.d.uid) == (Profile.d.uid if i == 0 else oth[i - 1].uid)) else "READY", q.get_center() + Vector2(0, 18), 14, UI.DIM, "cm", 1)
		else: ico("plus", q.get_center(), 22, Color(1, 1, 1, 0.35 + 0.4 * h(id)))
# ---- mode select ------------------------------------------------------------------------------
func _modes(b: Rect2) -> void:
	var P := Profile.d; var q: Dictionary = P.play; var x := b.position.x; var y := b.position.y; tx("SELECT OPERATION", Vector2(x, y + 40), 50, UI.TXT, "h"); y += 66; var Qs := [["quick", "QUICK MATCH", "Live queue with AI backfill", "play"], ["ranked", "RANKED", "Your rating on the line", "trophy"], ["practice", "PRACTICE", "Offline, you set the skill", "user"]]
	for i in 3:
		var r := Rect2(x, y + i * 88, 290, 78); var on: bool = q.queue == Qs[i][0] or (q.queue == "range" and i == 2); if hit("m.q%d" % i, r): q.queue = Qs[i][0]
		box(r, Color(UI.ACC, 0.16) if on else Color(0.09, 0.10, 0.115, 0.9).lerp(Color(0.16, 0.18, 0.2), h("m.q%d" % i)), 9, UI.ACC if on else UI.LINE); ico(Qs[i][3], Vector2(x + 34, r.get_center().y), 28, UI.ACC if on else UI.DIM); tx(Qs[i][1], Vector2(x + 64, r.position.y + 35), 25, UI.TXT, "cb"); tx(Qs[i][2], Vector2(x + 64, r.position.y + 59), 16, UI.DIM, "b")
	var yy := y + 3 * 88 + 12
	if q.queue == "practice": tx("ENEMY SKILL", Vector2(x, yy + 14), 18, UI.DIM); var ks := DB.DIFF.keys(); var ni := seg("m.diff", Rect2(x, yy + 24, 290, 44), ["ROOKIE", "REGULAR", "HARD", "VETERAN"], ks.find(q.diff), 17); q.diff = ks[ni]
	elif q.queue == "ranked": var ri := Profile.rank_info(); rank_badge(Vector2(x + 34, yy + 40), 28, ri.tier); tx("%s %s" % [ri.name.to_upper(), ["", "I", "II", "III", "IV"][ri.div]], Vector2(x + 76, yy + 36), 24, UI.TXT, "cb"); tx("%d points" % ri.pts, Vector2(x + 76, yy + 58), 17, UI.DIM)
	var gx := x + 320; var gw := b.end.x - gx; var ms := ["tdm", "dom", "hp", "snd", "ffa"]; var ch := (size.y - y - 150) / 2.0 - 6
	for i in ms.size():
		var top := i < 3; var cw := (gw - 24) / 3.0 if top else (gw - 12) / 2.0; var k: String = ms[i]; var M: Dictionary = DB.MODES[k]; var r := Rect2(gx + (i if top else i - 3) * (cw + 12), y + (0.0 if top else ch + 12), cw, ch); var on: bool = q.mode == k; var id := "m.m" + k; if hit(id, r): q.mode = k
		box(r, Color(0.05, 0.06, 0.07, 1), 9, Color(0, 0, 0, 0)); cover(map_tex(["kasir", "meridian", "foundry", "whiteout", "proving"][i]), r.grow(-2), Color(0.42, 0.42, 0.42).lerp(Color(0.9, 0.9, 0.9), maxf(h(id) * 0.6, 1.0 if on else 0.0)), 1.03 + 0.04 * h(id)); fade_y(Rect2(r.position.x + 2, r.position.y + ch * 0.35, cw - 4, ch * 0.65 - 2), Color(0.03, 0.036, 0.043, 0), Color(0.03, 0.036, 0.043, 0.94)); if on: box(r, Color(0, 0, 0, 0), 9, UI.ACC); box(r.grow(-1), Color(0, 0, 0, 0), 9, UI.ACC)
		tx(M.n.to_upper(), Vector2(r.position.x + 16, r.end.y - 38), 30, UI.TXT, "hb"); tx(M.d, Vector2(r.position.x + 16, r.end.y - 15), 17, UI.DIM, "b"); tx("%dV%d" % [M.size, M.size] if M.teams else "%d PLAYERS" % M.size, Vector2(r.end.x - 14, r.position.y + 28), 18, UI.TXT, "cb", 2)
	yy = size.y - 78; var maps := ["auto"] + DB.MP_MAPS; var mx := gx; tx("MAP", Vector2(mx, yy - 8), 17, UI.DIM)
	for k in maps:
		if k != "auto" and not Packs.available(k): continue
		var s: String = "ANY" if k == "auto" else DB.MAPS[k].n; var w := UI.font("cb").get_string_size(s, 0, -1, 20).x + 30; var r := Rect2(mx, yy, w, 42); var on: bool = q.map == k; if hit("m.map" + k, r): q.map = k
		box(r, UI.ACC if on else Color(0.11, 0.125, 0.14, 0.95), 6, UI.LINE); tx(s, r.get_center() + Vector2(0, 7), 20, Color(0.06, 0.075, 0.03) if on else UI.TXT, "cb", 1); mx += w + 8
	if btn("m.ok", Rect2(x, size.y - 92, 290, 62), "CONFIRM", true, "check", 28): Profile.save(); go("home")
# ---- matchmaking ------------------------------------------------------------------------------
func play() -> void:
	if _new_here(): offer = true; return
	var q: Dictionary = Profile.d.play; if q.queue == "practice": Game.start({"mode": q.mode, "map": _map(q), "diff": q.diff}); return
	if Online.party.size() and Online.party.get("leader", "") != Profile.d.uid: toast("Only the party leader can start"); return
	find_t = 0.0; modal = "find"; find_msg = ""
	if Online.on(): Online.find(q.mode, q.queue == "ranked", q.map)
	else: Online.open()
func _map(q: Dictionary) -> String:
	if q.map != "auto": return q.map
	var L := Packs.list(); return L.pick_random()
func _cancel() -> void: find_t = -1.0; modal = ""; Online.cancel(); Sfx.ui("ui/back")
func _matched(info: Dictionary) -> void: find_msg = "MATCH FOUND"; find_t = 900.0; Online.connect_match(info)
func _finding() -> void:
	var q: Dictionary = Profile.d.play; find_t += dt; layer_ = "find"; rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.026, 0.032, 0.86)); var c := Vector2(size.x * 0.5, size.y * 0.42); for i in 4: arc(c, 60 + i * 34, 0, TAU, Color(1, 1, 1, 0.08), 1.5)
	var a := t * 2.4; for i in 22: arc(c, 162, a - i * 0.05 - 0.05, a - i * 0.05, Color(UI.ACC, 0.5 * (1.0 - i / 22.0)), 3.0); line(c, c + Vector2.from_angle(a - i * 0.03) * 160, Color(UI.ACC, 0.16 * (1.0 - i / 22.0)), 2.0)
	var found: int = Online.queue.get("found", 1); var need: int = Online.queue.get("need", DB.MODES[q.mode].size * maxi(1, DB.MODES[q.mode].teams)); for i in mini(found, 24): disc(c + Vector2.from_angle(i * 2.4) * (40 + (i * 37) % 110), 5, UI.ACC if i == 0 else UI.FRIEND)
	var live := Online.on() or find_t > 800.0; var msg := find_msg if find_msg != "" else ("SEARCHING" if live else ("CONTACTING MATCHMAKING" if Online.state == "connecting" else "NO LIVE SERVER")); tx(msg, c + Vector2(0, 226), 40, UI.TXT, "hb", 1); tx(DB.MODES[q.mode].n.to_upper() + ("  /  RANKED" if q.queue == "ranked" else ""), c + Vector2(0, 254), 21, UI.ACC, "c", 1)
	if live and find_t < 800.0: tx("%s     %d / %d OPERATORS" % [UI.mmss(find_t), found, need], c + Vector2(0, 284), 20, UI.DIM, "cm", 1)
	elif find_t < 800.0: tx("Deploying with AI operators instead", c + Vector2(0, 284), 20, UI.DIM, "b", 1)
	if not live and Online.state == "off" and find_t > 1.6: find_t = -1.0; modal = ""; layer_ = ""; var tier: int = Profile.rank_info().tier; Game.start({"mode": q.mode, "map": _map(q), "ranked": q.queue == "ranked", "diff": ["recruit", "regular", "regular", "hardened", "hardened", "veteran", "veteran", "veteran"][tier] if q.queue == "ranked" else ("recruit" if Profile.d.level < 3 else ("regular" if Profile.d.level < 14 else "hardened"))}); return
	if Online.on() and Online.queue.is_empty() and find_t > 1.0 and find_t < 800.0: Online.find(q.mode, q.queue == "ranked", q.map)
	if find_t < 800.0 and btn("f.no", Rect2(size.x * 0.5 - 110, size.y - 96, 220, 56), "CANCEL", false, "close"): _cancel()
	if find_t > 912.0: _cancel(); toast("Could not reach the match server")
	layer_ = ""
func _popup() -> void:
	pop_t += dt; layer_ = "pop"; modal = "pop"; var a := minf(1.0, pop_t * 5.0); alpha = a; rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.026, 0.032, 0.84)); var w := 620.0; var hh := 120.0 + pop.size() * 74; var r := Rect2(size.x * 0.5 - w * 0.5, size.y * 0.5 - hh * 0.5, w, hh); box(r, Color(0.08, 0.092, 0.105, 0.98), 14, Color(UI.ACC, 0.5))
	for i in pop.size(): var y := r.position.y + 26 + i * 74; ico(pop[i][0], Vector2(r.position.x + 58, y + 30), 44, UI.ACC); tx(pop[i][1], Vector2(r.position.x + 104, y + 28), 28, UI.TXT, "cb"); tx(pop[i][2], Vector2(r.position.x + 104, y + 54), 20, UI.DIM, "b")
	if btn("pop.ok", Rect2(size.x * 0.5 - 100, r.end.y - 74, 200, 52), "CLOSE", true) or (released and not r.has_point(ptr) and pop_t > 0.4): pop = []; modal = ""
	layer_ = ""; alpha = 1.0
