class_name TouchLayer
extends Control
## Multi-touch controls: floating stick, look pad, draggable buttons. Positions, sizes and opacity come from the player's HUD layout.
const DEF := { # anchor corner, x, y, radius, icon, command bit
	"fire": ["br", -176, -196, 58, "fire", Cmd.FIRE], "ads": ["br", -66, -276, 39, "ads", Cmd.ADS], "jump": ["br", -62, -164, 38, "jump", Cmd.JUMP], "crouch": ["br", -152, -70, 36, "crouch", Cmd.CROUCH], "prone": ["br", -240, -54, 28, "prone", Cmd.PRONE], "reload": ["br", -300, -136, 34, "reload", Cmd.RELOAD], "melee": ["br", -56, -64, 31, "melee", Cmd.MELEE],
	"lethal": ["br", -330, -48, 31, "grenade", Cmd.LETHAL], "tact": ["br", -406, -48, 31, "flash", Cmd.TACT], "fire2": ["bl", 118, -384, 42, "fire", Cmd.FIRE], "use": ["br", -420, -230, 40, "use", Cmd.USE], "pause": ["tr", -38, 38, 24, "pause", 0], "score": ["tr", -92, 38, 24, "score", 0], "stick": ["bl", 168, -168, 82, "", 0], "chat": ["tr", -146, 38, 24, "chat", 0], "mic": ["tr", -200, 38, 24, "mic", 0]}
var pc: PlayerCtl; var move := Vector2.ZERO; var held := 0; var sprint := false; var t := {}; var stick_i := -1; var stick_o := Vector2.ZERO; var stick_p := Vector2.ZERO; var look_i := -1; var press_t := {}; var on := false; var vel := Vector2.ZERO; var edit := false; var pad: Control; var sig := 0; var psig := 0; var fing := Fingers.new(); var still := Still.new()
func setup(p: PlayerCtl) -> void: pc = p; set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; on = Settings.touch; visible = on; still.face.draw.connect(_paint); add_child(still); pad = Control.new(); pad.set_anchors_and_offsets_preset(PRESET_FULL_RECT); pad.mouse_filter = MOUSE_FILTER_IGNORE; add_child(pad); pad.draw.connect(_draw_stick)
static func spec(id: String) -> Array: # resolved [anchor, x, y, r, icon, bit, alpha]
	var d: Array = DEF[id].duplicate(); var l: Dictionary = Settings.v.layout.get(id, {}); if l.size(): d[1] = float(l.x); d[2] = float(l.y); d[3] = float(DEF[id][3]) * float(l.get("s", 1.0))
	d.append(float(l.get("a", 1.0)) if l.size() else 1.0); return d
static func place(d: Array, sz: Vector2) -> Vector2: return Vector2(d[1], d[2]) + {"br": sz, "bl": Vector2(0, sz.y), "tr": Vector2(sz.x, 0), "tl": Vector2.ZERO, "bc": Vector2(sz.x * 0.5, sz.y)}[d[0]]
func usable(id: String) -> bool:
	if id == "stick": return false
	if id == "use": return pc.hud.prompt != ""
	if id == "mic": return pc.voice != null and Settings.v.voice and Settings.v.ptt
	return true
func hit(p: Vector2) -> String:
	var best := ""; var bd := 1e9
	for id in DEF: if usable(id): var d := spec(id); var l := place(d, size).distance_to(p); if l < d[3] * 1.22 and l < bd: bd = l; best = id
	return best
func _input(e: InputEvent) -> void:
	if not on or pc == null or pc.hud.menu_open(): _release_all(); return
	if e is InputEventScreenTouch:
		if e.pressed: _down(fing.press(e), e.position)
		else: _up(fing.lift(e))
	elif e is InputEventScreenDrag:
		var n := fing.find(e); if n >= 0: _drag(n, e.position, fing.moved(n, e.position))
## a call, the control centre or another tab can swallow the moment a finger is lifted
func _notification(what: int) -> void: if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_WINDOW_FOCUS_OUT]: _release_all()
func _release_all() -> void: fing.clear(); if t.size() or stick_i >= 0 or look_i >= 0: t.clear(); held = 0; stick_i = -1; look_i = -1; move = Vector2.ZERO; sprint = false
func _down(i: int, p: Vector2) -> void:
	if pc.hud.tap(p): return
	var id := hit(p)
	if id != "":
		var d := spec(id); var bit: int = d[5]; t[i] = id; press_t[id] = 0.0; Settings.buzz(9, 0.25)
		match id:
			"pause": pc.hud.toggle_pause()
			"score": pc.hud.show_score = true
			"chat": pc.hud.toggle_chat()
			"mic": pc.voice.talk(true)
			"ads":
				if Settings.v.ads_hold: held |= bit
				else: pc.ads_tog = not pc.ads_tog
			"fire", "fire2", "jump", "use": held |= bit; pc.press(bit)
			_: pc.press(bit)
		return
	if p.x < size.x * 0.42 and stick_i < 0: stick_i = i; var c := place(spec("stick"), size); stick_o = c if p.distance_to(c) < 60.0 else p; stick_p = p; _stick(); return
	look_i = i
func _up(i: int) -> void:
	if i == stick_i: stick_i = -1; move = Vector2.ZERO; sprint = false
	if i == look_i: look_i = -1
	if t.has(i):
		var id: String = t[i]
		t.erase(i)
		if id == "score": pc.hud.show_score = false
		if id == "mic": pc.voice.talk(false)
		var bit: int = DEF[id][5]; var still := false; for k in t.values(): if DEF[k][5] == bit: still = true
		if not still: held &= ~bit
func _drag(i: int, p: Vector2, r: Vector2) -> void:
	if i == stick_i: stick_p = p; _stick(); return
	if i == look_i or (t.has(i) and t[i] in ["fire", "ads", "jump", "lethal", "tact"]):
		var k := 118.0 / size.y * float(Settings.v.sens) * pc._zoom_sens() * pc.friction(); if Settings.v.accel: k *= clampf(0.72 + r.length() * 0.028, 0.72, 1.7)
		pc.look(-r.x * k, -r.y * k)
func _stick() -> void:
	var R: float = spec("stick")[3]; var d := stick_p - stick_o; var l := d.length(); if l > R * 1.7: stick_o += d.normalized() * (l - R * 1.7); d = stick_p - stick_o; l = d.length()
	var v := d / maxf(R, 1.0); var ln := v.length(); move = Vector2.ZERO if ln < 0.12 else Vector2(v.x, -v.y) / ln * clampf((ln - 0.12) / 0.7, 0, 1); sprint = move.y > 0.72 and absf(move.x) < 0.6 and (ln > 1.12 or (Settings.v.sprint_auto and ln > 0.92))
func tick(dt: float) -> void:
	if on != Settings.touch: on = Settings.touch; visible = on; _release_all(); pc.capture(not on and not pc.hud.menu_open())
	for k in press_t: press_t[k] += dt
	# buttons are drawn again only when something about them changed, that is most of this layer's cost
	var me := pc.m.me; if me == null: return
	var s := hash([on, t.values(), pc.ads_tog, me.alive, me.stance, me.lethal, me.lethal_n, me.tact, me.tact_n, pc.hud.prompt != "", int(24.0 * me.rel_t / maxf(me.rel_len, 0.01)), pc.hud.menu_open(), Settings.v.hud_alpha, size, usable("mic")]); if s != sig: sig = s; _show()
	var q := hash([on, stick_i, stick_o.round(), stick_p.round(), sprint, me.alive, pc.hud.menu_open(), Settings.v.hud_alpha, size]); if q != psig: psig = q; pad.queue_redraw()
func _show() -> void:
	still.visible = on and not pc.hud.menu_open(); if not still.visible: return
	var parts := []; for id in DEF: if usable(id) and (pc.m.me.alive or id in ["pause", "score", "chat"]): var d := spec(id); var r: float = d[3] * 1.25 + 6.0; parts.append(Rect2(place(d, size) - Vector2(r, r), Vector2(r, r) * 2.0))
	still.cover(parts); still.repaint()
func _draw_stick() -> void:
	if not on or pc == null or pc.hud.menu_open() or not pc.m.me or not pc.m.me.alive: return
	var A: float = Settings.v.hud_alpha; var sk := spec("stick"); var c := stick_o if stick_i >= 0 else place(sk, size); var R: float = sk[3]
	pad.draw_arc(c, R, 0, TAU, 48, Color(1, 1, 1, 0.26 * A), 2.0, true); Icon.disc(pad, c, R, Color(0, 0, 0, 0.16 * A)); Icon.disc(pad, c + (stick_p - stick_o).limit_length(R) if stick_i >= 0 else c, R * 0.40, Color(1, 1, 1, (0.46 if stick_i >= 0 else 0.26) * A)); if sprint: Icon.draw(pad, "chevron", c - Vector2(0, R + 26), 30, Color(UI.ACC, 0.9 * A))
## all buttons, painted again only when one of them looks different
func _paint() -> void:
	if pc == null or not pc.m.me: return
	var f := still.face
	var A: float = Settings.v.hud_alpha; var alive := pc.m.me.alive
	for id in DEF:
		if not usable(id) or (not alive and not id in ["pause", "score", "chat"]): continue
		var d := spec(id); var p := place(d, size); var r: float = d[3]; var a: float = A * float(d[6]); var dn: bool = id in t.values(); var act: bool = (id == "ads" and pc.ads_tog) or (id == "crouch" and pc.m.me.stance == Pawn.CROUCH) or (id == "prone" and pc.m.me.stance == Pawn.PRONE); var ic: String = d[4]; var n := -1
		if id == "lethal": ic = {"frag": "grenade", "charge_s": "sticky", "knife": "melee"}.get(pc.m.me.lethal, "grenade"); n = pc.m.me.lethal_n
		elif id == "tact": ic = pc.m.me.tact; n = pc.m.me.tact_n
		var hot: bool = id in ["fire", "fire2"]; var fillc := Color(UI.ACC, 0.30 * a) if act else (Color(1, 1, 1, 0.30 * a) if dn else Color(0.02, 0.03, 0.04, 0.34 * a)); f.draw_circle(p, r * (0.95 if dn else 1.0), fillc); f.draw_arc(p, r * (0.95 if dn else 1.0), 0, TAU, 40, Color(UI.ACC if act or (hot and dn) else Color.WHITE, (0.85 if act or dn else 0.38) * a), 2.0 if not hot else 2.6, true)
		if hot: f.draw_arc(p, r * 0.86, 0, TAU, 40, Color(1, 1, 1, 0.14 * a), 1.0, true)
		if id == "reload" and pc.m.me.rel_t > 0.0: f.draw_arc(p, r + 4, -PI / 2, -PI / 2 + TAU * (1.0 - pc.m.me.rel_t / pc.m.me.rel_len), 36, UI.ACC, 3.5, true)
		Icon.draw(f, ic, p, r * (1.02 if hot else 1.10), Color(1, 1, 1, (0.95 if n != 0 else 0.28) * a)); if n > 0: f.draw_circle(p + Vector2(r * 0.72, -r * 0.72), 10, Color(0, 0, 0, 0.7 * a)); UI.text(f, str(n), p + Vector2(r * 0.72, -r * 0.72 + 5.5), 16, Color(1, 1, 1, a), "cb", 1, false)
