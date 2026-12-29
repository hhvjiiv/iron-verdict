class_name HudPlate
extends Still
## The parts of the heads-up display that change a few times a second at most: score, kill feed, health, ammunition and the dial of the radar.
var h: Hud; var seen := 0
func setup(hud: Hud) -> void: h = hud; show_behind_parent = true; face.draw.connect(_paint)
func _blink() -> bool: return fmod(h.t, 1.0) < 0.5
func frame() -> void:
	var me := h.m.me; visible = me != null and h.res.is_empty(); if not visible: return
	var q := hash(_look(me)); if q == seen: return
	seen = q; var cx := size.x * 0.5; var parts := [Rect2(14, 14, 192, 192), Rect2(cx - 226, 6, 452, 84)]; if h.m.feed.size(): parts.append(Rect2(size.x - 440, 8, 440, 250))
	if me.alive: parts.append_array([Rect2(cx - 156, size.y - 126, 312, 126)] if Settings.touch else [Rect2(0, size.y - 190, 520, 190), Rect2(size.x - 640, size.y - 250, 640, 250)])
	cover(parts); repaint()
## everything the picture depends on, in steps no finer than the eye can tell
func _look(me: Pawn) -> Array:
	var m := h.m; var o := [size, grain(), Settings.touch, me.alive, me.team]
	if not m.mode.id in ["br", "range"]:
		var tm: float = m.mode.clock if m.authority else h.pub.get("clock", m.mode.clock); o.append_array([UI.mmss(tm), tm < 30.0 and _blink()])
		if m.mode.info.teams == 2:
			o.append((m.mode.score if m.authority else h.pub.get("score", [0, 0])).hash()); for f in h.pub.get("flags", []): o.append_array([f[2], roundi(absf(f[3]) * 28.0)])
			if m.mode.id == "snd": for p in m.pawns.values(): o.append_array([p.team, p.alive])
		else: for p in m.pawns.values(): o.append(p.kills)
	for f in m.feed: o.append_array([f[0], ceili(clampf(5.0 - (m.time - f[0]), 0.0, 1.0) * 10.0)])
	if me.alive:
		var g := me.gun(); o.append_array([roundi(h.hp_show * 2.0), me.hp > 45.0, roundi(me.hp), roundi(me.armor), me.protect > 0.0, me.guns.size(), me.cur, me.lethal_n, me.tact_n]); if not g.is_empty(): o.append_array([g.id, g.mag, g.res, g.mode])
	return o
func _paint() -> void:
	var me := h.m.me; if me == null: return
	var o := Vector2(110, 110); face.draw_circle(o, 91, Color(0.03, 0.036, 0.042, 0.66)); face.draw_arc(o, 89.5, 0, TAU, 56, Color(1, 1, 1, 0.24), 2.0, true) # the radar draws its map over this
	_score(face, me); _feed(face); if me.alive: _vitals(face, me); _ammo(face, me)
func _score(c: Control, me: Pawn) -> void:
	if h.m.mode.id in ["br", "range"]: return
	var cx := size.x * 0.5
	var tm: float = h.m.mode.clock if h.m.authority else h.pub.get("clock", h.m.mode.clock); var urgent := tm < 30.0; UI.panel(c, Rect2(cx - 46, 10, 92, 38), Color(0.04, 0.047, 0.055, 0.86), 6); UI.text(c, UI.mmss(tm), Vector2(cx, 39), 30, UI.FOE if urgent and _blink() else UI.TXT, "cb", 1, false)
	if h.m.mode.info.teams == 2:
		var s: Array = h.m.mode.score if h.m.authority else h.pub.get("score", [0, 0]); var lim: float = h.m.mode.info.limit; var a: int = s[me.team]; var b: int = s[1 - me.team]
		for i in 2: var v := a if i == 0 else b; var col := UI.FRIEND if i == 0 else UI.FOE; var sg := -1.0 if i == 0 else 1.0; var x0 := cx + sg * 50; var r := Rect2(minf(x0, x0 + sg * 168), 10, 168, 38); UI.panel(c, r, Color(col.r * 0.16, col.g * 0.16, col.b * 0.16, 0.80), 6, Color(col, 0.35)); var w := 164.0 * clampf(v / lim, 0, 1); c.draw_rect(Rect2(x0 + (2 if i else -2 - w), 43, w, 4), col); UI.text(c, str(v), Vector2(cx + sg * 74, 39), 31, Color.WHITE, "cx", 1, false); UI.text(c, "ALLIES" if i == 0 else "ENEMY", Vector2(cx + sg * 210, 35), 18, Color(col, 0.95), "c", 2 if i else 0, false)
		var y := 66.0; if h.m.mode.id == "snd": for i in 2: var tid := me.team if i == 0 else 1 - me.team; var n := 0; for p in h.m.pawns.values(): if p.team == tid: var sg := -1.0 if i == 0 else 1.0; Icon.draw(c, "user", Vector2(cx + sg * (64 + n * 24), y), 18, Color(UI.FRIEND if i == 0 else UI.FOE, 0.95 if p.alive else 0.22)); n += 1
		var fl: Array = h.pub.get("flags", [])
		for i in fl.size():
			var f: Array = fl[i]; var q := Vector2(cx + (i - 1) * 44, 70); var col: Color = Color(0.85, 0.85, 0.83) if f[2] < 0 else (UI.FRIEND if f[2] == me.team else UI.FOE); c.draw_circle(q, 15, Color(col.r * .2, col.g * .2, col.b * .2, 0.8)); c.draw_arc(q, 15, 0, TAU, 28, Color(col, 0.35), 2.0, true); if absf(f[3]) > 0.02: c.draw_arc(q, 15, -PI / 2, -PI / 2 + TAU * absf(f[3]), 28, col, 3.0, true)
			UI.text(c, f[0], q + Vector2(0, 8), 21, Color.WHITE, "cx", 1, false)
	else:
		var ps := h.m.pawns.values(); ps.sort_custom(func(x: Pawn, y: Pawn) -> bool: return x.kills > y.kills); var pl := ps.find(me) + 1; UI.panel(c, Rect2(cx - 218, 10, 168, 38), Color(UI.FRIEND.r * .16, UI.FRIEND.g * .16, UI.FRIEND.b * .16, 0.8), 6); UI.text(c, "#%d  YOU  %d" % [pl, me.kills], Vector2(cx - 134, 38), 23, UI.FRIEND, "cb", 1, false); var ld: Pawn = ps[0] if ps[0] != me else (ps[1] if ps.size() > 1 else me); UI.panel(c, Rect2(cx + 50, 10, 168, 38), Color(UI.FOE.r * .16, UI.FOE.g * .16, UI.FOE.b * .16, 0.8), 6); UI.text(c, "%s  %d" % [ld.pname.left(11), ld.kills], Vector2(cx + 134, 38), 22, UI.FOE, "cb", 1, false)
func _feed(c: Control) -> void:
	var y := 78.0 if Settings.touch else 30.0
	for f in h.m.feed:
		var age: float = h.m.time - f[0]; if age > 5.0: continue
		var a := clampf(5.0 - age, 0, 1); var e: Array = f[1]; var v: Pawn = h.m.pawns.get(e[0]); var k: Pawn = h.m.pawns.get(e[1]); if v == null: continue
		var x := size.x - 20.0; var ft := UI.font("c"); var w2 := ft.get_string_size(v.pname, 0, -1, 18).x; var ic := h.wicon(e[2]); var kw := ft.get_string_size(k.pname, 0, -1, 18).x if k and k != v else 0.0; var tw := w2 + kw + 74 + (22 if e[3] else 0) + 20; var own := k == h.m.me or v == h.m.me; c.draw_rect(Rect2(x - tw, y - 17, tw, 25), Color(0.03, 0.035, 0.04, 0.62 * a)); if own: c.draw_rect(Rect2(x - tw, y - 17, 3, 25), Color(UI.ACC, a))
		x -= 9; UI.text(c, v.pname, Vector2(x, y + 2), 18, Color(UI.FRIEND if h.ally(v) else UI.FOE, a), "c", 2, false); x -= w2 + 8; if e[3]: Icon.draw(c, "head", Vector2(x - 9, y - 4), 18, Color(1, 1, 1, a)); x -= 24
		if ic: c.draw_texture_rect(ic, Rect2(x - 58, y - 15, 58, 21.75), false, Color(1, 1, 1, a))
		else: Icon.draw(c, "skull", Vector2(x - 26, y - 4), 18, Color(1, 1, 1, a))
		x -= 66; if k and k != v: UI.text(c, k.pname, Vector2(x, y + 2), 18, Color(UI.FRIEND if h.ally(k) else UI.FOE, a), "c", 2, false)
		y += 29
## soft dark corner so white text survives bright sand and snow
func _corner(c: Control, r: Rect2, right: bool) -> void:
	var z := Color(0.02, 0.025, 0.03, 0.0); var d := Color(0.02, 0.025, 0.03, 0.62); c.draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]), PackedColorArray([z, z, d if right else z, z if right else d]))
func _vitals(c: Control, me: Pawn) -> void:
	if not Settings.touch: _corner(c, Rect2(0, size.y - 190, 520, 190), false)
	var x := 24.0; var y := size.y - 34.0; if Settings.touch: x = size.x * 0.5 - 150; y = size.y - 104
	var w := 300.0; var hv := clampf(h.hp_show / 100.0, 0, 1); var col := UI.TXT if me.hp > 45.0 else UI.FOE; c.draw_rect(Rect2(x, y, w, 7), Color(0, 0, 0, 0.5)); c.draw_rect(Rect2(x, y, w * hv, 7), col); for i in range(1, 4): c.draw_rect(Rect2(x + w * i / 4.0 - 1, y, 2, 7), Color(0, 0, 0, 0.45))
	if me.armor > 0.0 or h.m.mode.id == "br": c.draw_rect(Rect2(x, y - 8, w, 4), Color(0, 0, 0, 0.5)); c.draw_rect(Rect2(x, y - 8, w * me.armor / 150.0, 4), UI.FRIEND)
	if not Settings.touch: Icon.draw(c, "heart", Vector2(x + 9, y - 20), 16, col); UI.text(c, str(maxi(1, roundi(me.hp))), Vector2(x + 24, y - 12), 26, col, "cb")
	if me.protect > 0.0: UI.text(c, "SPAWN PROTECTION", Vector2(x + w, y - 12), 16, UI.ACC, "c", 2)
func _ammo(c: Control, me: Pawn) -> void:
	var g := me.gun(); if g.is_empty(): return
	if not Settings.touch: _corner(c, Rect2(size.x - 640, size.y - 250, 640, 250), true)
	var tch := Settings.touch; var cx := size.x * 0.5; var y := size.y - 20.0; var lowa: bool = g.mag <= int(g.st.mag) * 0.28
	if tch:
		var r := Rect2(cx - 150, size.y - 92, 300, 74); UI.panel(c, r, Color(0.04, 0.047, 0.055, 0.60), 8); var ic := h.wicon(g.id); if ic: c.draw_texture_rect(ic, Rect2(r.position + Vector2(12, 14), Vector2(122, 45.7)), false, Color(1, 1, 1, 0.95))
		UI.text(c, str(g.mag), Vector2(cx + 64, size.y - 42), 46, UI.FOE if lowa else UI.TXT, "cx", 2, false); UI.text(c, "/ %d" % g.res, Vector2(cx + 72, size.y - 42), 22, UI.DIM, "c", 0, false); UI.text(c, String(g.st.modes[g.mode]).to_upper(), Vector2(cx + 136, size.y - 26), 14, UI.DIM, "c", 2, false); if me.guns.size() > 1: var o: Dictionary = me.guns[(me.cur + 1) % me.guns.size()]; var i2 := h.wicon(o.id); if i2: c.draw_texture_rect(i2, Rect2(cx + 96, size.y - 86, 46, 17), false, Color(1, 1, 1, 0.45))
	else:
		var x := size.x - 26.0; var w := UI.text(c, "%d" % g.res, Vector2(x, y - 8), 28, UI.DIM, "c", 2); var w2 := UI.text(c, str(g.mag), Vector2(x - w - 14, y - 8), 64, UI.FOE if lowa else UI.TXT, "cx", 2); c.draw_rect(Rect2(x - w - 9, y - 42, 2, 34), Color(1, 1, 1, 0.25)); var ic := h.wicon(g.id); if ic: c.draw_texture_rect(ic, Rect2(x - w - w2 - 176, y - 58, 146, 54.7), false, Color(1, 1, 1, 0.9))
		UI.text(c, "%s   %s" % [g.st.n, String(g.st.modes[g.mode]).to_upper()], Vector2(x, y - 66), 17, UI.DIM, "c", 2); var ix := x - 12; for q in [[me.lethal, me.lethal_n], [me.tact, me.tact_n]]: Icon.draw(c, {"frag": "grenade", "charge_s": "sticky", "knife": "melee"}.get(q[0], q[0]), Vector2(ix - 14, y - 98), 26, Color(1, 1, 1, 0.9 if q[1] > 0 else 0.25)); UI.text(c, str(q[1]), Vector2(ix + 4, y - 90), 17, UI.TXT, "cb"); ix -= 50
