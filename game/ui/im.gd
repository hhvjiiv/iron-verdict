class_name Im
extends Control
## Immediate mode toolkit on top of _draw: widgets are drawn and hit tested in one call, with eased hover/press states,
## clipped kinetic scrolling and pad/keyboard focus. Screens override `ui()`.
class Pane extends Control:
	var inner: Inner; var used := 0
	func _init() -> void: clip_contents = true; mouse_filter = MOUSE_FILTER_IGNORE; inner = Inner.new(); add_child(inner)
class Inner extends Node2D: # not a Control: those are culled by their own rectangle, which leaves the screen while scrolling
	var im: Im; var body: Callable; var o := Vector2.ZERO; var clip := Rect2(); var alpha := 1.0; var layer := ""
	func _draw() -> void:
		if not body.is_valid(): return
		var k := [im.cv, im.off, im.clip, im.alpha, im.layer_]; im.cv = self; im.off = o; im.clip = clip; im.alpha = alpha; im.layer_ = layer; body.call(); im.cv = k[0]; im.off = k[1]; im.clip = k[2]; im.alpha = k[3]; im.layer_ = k[4]
var cv: CanvasItem; var ptr := Vector2(-1, -1); var down := false; var pressed := false; var released := false; var q_press := false; var q_rel := false; var press_at := Vector2.ZERO; var st := {}; var t := 0.0; var dt := 0.016; var scrolls := {}; var drag := ""; var moved := false; var off := Vector2.ZERO; var clip := Rect2(); var focus := ""; var foc: Array = []; var foc_go := false; var q_go := false; var nav := Vector2i.ZERO; var modal := ""; var layer_ := ""; var finger := -1; var fing := Fingers.new(); var last_ptr := Vector2.ZERO; var foc_vis := false; var alpha := 1.0; var panes := {}; var frame := 0; var eaten := false
func _ready() -> void: cv = self; set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; set_process_input(true)
## a screen that goes away under a finger never hears it lift
func _notification(what: int) -> void: if what in [NOTIFICATION_VISIBILITY_CHANGED, NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED]: finger = -1; down = false; fing.clear()
func _input(e: InputEvent) -> void:
	if not is_visible_in_tree(): return
	if e is InputEventMouseButton and e.device == InputEvent.DEVICE_ID_EMULATION: return
	if e is InputEventMouseMotion and e.device == InputEvent.DEVICE_ID_EMULATION: return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT: _p(e.position, e.pressed)
	elif e is InputEventMouseMotion: ptr = e.position; foc_vis = false
	elif e is InputEventScreenTouch:
		var n := fing.press(e) if e.pressed else fing.lift(e)
		if e.pressed and finger < 0: finger = n; _p(e.position, true)
		elif not e.pressed and n >= 0 and n == finger: finger = -1; _p(e.position, false)
	elif e is InputEventScreenDrag:
		if finger >= 0 and fing.find(e) == finger: ptr = e.position
	elif e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		for k in scrolls: if (scrolls[k].r as Rect2).has_point(e.position) and scrolls[k].f >= frame - 2: scrolls[k].v += (-1.0 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0) * 900.0
	elif (e is InputEventJoypadButton and e.pressed) or (e is InputEventKey and e.pressed): _nav(e)
func _p(p: Vector2, d: bool) -> void:
	ptr = p; foc_vis = false
	if d: down = true; q_press = true; press_at = p; moved = false; last_ptr = p
	else: down = false; q_rel = true
func _nav(e: InputEvent) -> void:
	var k := 0
	if e is InputEventJoypadButton: k = {JOY_BUTTON_DPAD_UP: 1, JOY_BUTTON_DPAD_DOWN: 2, JOY_BUTTON_DPAD_LEFT: 3, JOY_BUTTON_DPAD_RIGHT: 4, JOY_BUTTON_A: 5, JOY_BUTTON_B: 6}.get(e.button_index, 0)
	else: k = {KEY_UP: 1, KEY_DOWN: 2, KEY_LEFT: 3, KEY_RIGHT: 4, KEY_ENTER: 5, KEY_ESCAPE: 6}.get(e.keycode, 0)
	match k:
		1: nav = Vector2i(0, -1)
		2: nav = Vector2i(0, 1)
		3: nav = Vector2i(-1, 0)
		4: nav = Vector2i(1, 0)
		5: q_go = true
		6: on_back()
	if k in [1, 2, 3, 4]: foc_vis = true
func on_back() -> void: pass
func _process(d: float) -> void:
	dt = minf(d, 0.05); t += dt; frame += 1; if nav != Vector2i.ZERO: _move_focus()
	pressed = q_press; released = q_rel; foc_go = q_go; q_press = false; q_rel = false; q_go = false; eaten = false; nav = Vector2i.ZERO; foc.clear(); if (down or released) and ptr.distance_to(press_at) > 12.0: moved = true
	for k in scrolls:
		var s: Dictionary = scrolls[k]; var dv: float = (ptr.y - last_ptr.y) if s.vert else (ptr.x - last_ptr.x)
		if drag == k and down: s.y -= dv; s.v = lerpf(s.v, -dv / dt, 0.4)
		else: s.y += s.v * dt; s.v *= exp(-dt * 4.5)
		var mx := maxf(0.0, s.h - (s.r.size.y if s.vert else s.r.size.x)); if not (drag == k and down) and (s.y < 0.0 or s.y > mx): s.y = lerpf(s.y, clampf(s.y, 0.0, mx), 1.0 - exp(-dt * 14.0)); s.v = 0.0
	for k in panes: if panes[k].used < frame - 1: panes[k].visible = false
	last_ptr = ptr; if not down: drag = ""
	queue_redraw()
func _draw() -> void: cv = self; off = Vector2.ZERO; clip = Rect2(Vector2.ZERO, size); layer_ = ""; ui()
func ui() -> void: pass
func _move_focus() -> void:
	var cur: Variant = null; for f in foc: if f[0] == focus: cur = f
	if cur == null:
		if foc.size(): focus = foc[0][0]
		return
	var c: Vector2 = (cur[1] as Rect2).get_center(); var best := 1e9; var b := focus
	for f in foc:
		if f[0] == focus: continue
		var v: Vector2 = (f[1] as Rect2).get_center() - c; var al := v.dot(Vector2(nav)); if al <= 4.0: continue
		var s := al + absf(v.dot(Vector2(nav.y, nav.x))) * 2.4; if s < best: best = s; b = f[0]
	focus = b; Sfx.ui("ui/tick", -8.0)
func ease_(id: String, to: float, sp := 14.0) -> float: var v: float = st.get(id, 0.0); v = lerpf(v, to, 1.0 - exp(-dt * sp)); st[id] = v; return v
func inside(r: Rect2, p: Vector2) -> bool: return r.has_point(p) and clip.has_point(p)
## core hit test. returns true on the frame the widget is activated
func hit(id: String, r: Rect2, snd := "ui/tap") -> bool:
	r.position += off
	if modal != layer_: st[id + ".h"] = lerpf(st.get(id + ".h", 0.0), 0.0, 0.3); st[id + ".p"] = 0.0; return false
	if clip.intersects(r): foc.append([id, r])
	var over := inside(r, ptr) and (not Settings.touch or down); var on := over and down and inside(r, press_at) and not moved; ease_(id + ".h", 1.0 if over or (foc_vis and focus == id) else 0.0); ease_(id + ".p", 1.0 if on else 0.0, 24.0)
	var go := released and not eaten and inside(r, ptr) and inside(r, press_at) and not moved; if foc_go and foc_vis and focus == id: go = true
	if go:
		eaten = true; if snd != "": Sfx.ui(snd, -2.0)
		Settings.buzz(8, 0.2)
	return go
## highlight only, never takes the tap away from widgets drawn on top
func hover(id: String, r: Rect2) -> void: r.position += off; ease_(id + ".h", 1.0 if modal == layer_ and inside(r, ptr) and (not Settings.touch or down) else 0.0)
func h(id: String) -> float: return st.get(id + ".h", 0.0)
func pr(id: String) -> float: return st.get(id + ".p", 0.0)
func tx(s: String, at: Vector2, sz: int, col := UI.TXT, f := "c", al := 0, sh := false) -> float: col.a *= alpha; return UI.text(cv, s, at, sz, col, f, al, sh)
func wrap(s: String, at: Vector2, w: float, sz: int, col := UI.TXT, f := "b", lh := 1.32) -> float:
	var ft := UI.font(f); var line := ""; var y := at.y
	for wd in s.split(" "):
		var n := wd if line == "" else line + " " + wd
		if ft.get_string_size(n, 0, -1, sz).x > w and line != "": tx(line, Vector2(at.x, y), sz, col, f); y += sz * lh; line = wd
		else: line = n
	if line != "": tx(line, Vector2(at.x, y), sz, col, f); y += sz * lh
	return y
func ico(n: String, at: Vector2, sz: float, col := UI.TXT) -> void: col.a *= alpha; Icon.draw(cv, n, at, sz, col)
func box(r: Rect2, col := UI.PANEL, k := 8.0, edge := UI.LINE) -> void: col.a *= alpha; edge.a *= alpha; UI.panel(cv, r, col, k, edge)
func rect(r: Rect2, col: Color) -> void: col.a *= alpha; cv.draw_rect(r, col)
func line(a: Vector2, b: Vector2, col := UI.LINE, w := 1.0) -> void: col.a *= alpha; cv.draw_line(a, b, col, w)
func disc(c: Vector2, r: float, col: Color) -> void: col.a *= alpha; cv.draw_circle(c, r, col)
func arc(c: Vector2, r: float, a: float, b: float, col: Color, w := 2.0) -> void: col.a *= alpha; cv.draw_arc(c, r, a, b, maxi(8, int(absf(b - a) * 10)), col, w, true)
func fade_x(r: Rect2, a: Color, b: Color) -> void: a.a *= alpha; b.a *= alpha; cv.draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]), PackedColorArray([a, b, b, a]))
func fade_y(r: Rect2, a: Color, b: Color) -> void: a.a *= alpha; b.a *= alpha; cv.draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]), PackedColorArray([a, a, b, b]))
func img(x: Texture2D, r: Rect2, col := Color.WHITE, fit := true) -> void:
	if x == null: return
	if fit: var k := minf(r.size.x / x.get_width(), r.size.y / x.get_height()); var z := x.get_size() * k; r = Rect2(r.get_center() - z * 0.5, z)
	col.a *= alpha; cv.draw_texture_rect(x, r, false, col)
func cover(x: Texture2D, r: Rect2, col := Color.WHITE, k := 1.0) -> void:
	if x == null: return
	var s := maxf(r.size.x / x.get_width(), r.size.y / x.get_height()) * k; var z := r.size / s; col.a *= alpha; cv.draw_texture_rect_region(x, r, Rect2((x.get_size() - z) * 0.5, z), col)
func prog(r: Rect2, v: float, col := UI.ACC) -> void: rect(r, Color(1, 1, 1, 0.12)); rect(Rect2(r.position, Vector2(r.size.x * clampf(v, 0, 1), r.size.y)), col)
func btn(id: String, r: Rect2, label: String, primary := false, icon := "", sz := 26, on := true) -> bool:
	var go := hit(id, r, "ui/tap" if on else "ui/error") and on; var u := h(id) if on else 0.0; var q := r.grow(-2.0 * pr(id)); var c := UI.ACC if primary else Color(0.13, 0.148, 0.165, 0.94)
	if primary: c = c.lerp(Color(0.93, 1.0, 0.62), u * 0.6)
	else: c = c.lerp(Color(0.24, 0.265, 0.29, 0.97), u)
	if not on: c = Color(0.10, 0.11, 0.12, 0.8)
	box(q, c, 8.0, Color(0, 0, 0, 0) if primary else Color(1, 1, 1, 0.10 + 0.25 * u)); var tc := Color(0.06, 0.075, 0.03) if primary and on else (UI.TXT if on else Color(1, 1, 1, 0.3)); var w := UI.font("cb").get_string_size(label, 0, -1, sz).x; var x := q.get_center().x
	if icon != "": var g := sz * 0.45 if label != "" else 0.0; x += (sz * 1.05 + g) * 0.5 if label != "" else 0.0; ico(icon, Vector2(x - w * 0.5 - (g + sz * 0.525 if label != "" else 0.0), q.get_center().y), sz * 1.1, tc)
	tx(label, Vector2(x, q.get_center().y + sz * 0.35), sz, tc, "cb", 1); return go
## clipped scrolling region. `body` draws in the same coordinates as the caller, `h_` is the content length
func scroll(id: String, r: Rect2, h_: float, body: Callable, vert := true) -> void:
	if not scrolls.has(id): scrolls[id] = {"y": 0.0, "v": 0.0, "r": r, "h": h_, "vert": vert, "f": 0}
	var s: Dictionary = scrolls[id]; s.r = r; s.h = h_; s.vert = vert; s.f = frame; if pressed and r.has_point(press_at) and modal == layer_ and drag == "": drag = id
	if not panes.has(id): var n := Pane.new(); n.inner.im = self; add_child(n); panes[id] = n
	var p: Pane = panes[id]; p.used = frame; p.visible = true; p.position = r.position; p.size = r.size; var o := Vector2(0, -s.y) if vert else Vector2(-s.y, 0); p.inner.position = -r.position + o; p.inner.o = o; p.inner.clip = r; p.inner.body = body; p.inner.alpha = alpha; p.inner.layer = layer_; p.inner.queue_redraw(); var L := r.size.y if vert else r.size.x
	if h_ > L + 1.0:
		var u: float = clampf(s.y / (h_ - L), 0, 1)
		var k := maxf(24.0, L * L / h_)
		if vert: rect(Rect2(r.end.x + 5, r.position.y + (L - k) * u, 3, k), Color(1, 1, 1, 0.25))
		else: rect(Rect2(r.position.x + (L - k) * u, r.end.y + 5, k, 3), Color(1, 1, 1, 0.25))
## popups, keyboards and messages: scrolling regions are nodes of their own and would lie on top of whatever the caller draws after them
var top_: Inner
func over(body: Callable) -> void:
	if top_ == null: top_ = Inner.new(); top_.im = self; top_.z_index = 1; add_child(top_)
	top_.body = body; top_.clip = Rect2(Vector2.ZERO, size); top_.queue_redraw()
func seen(r: Rect2) -> bool: return clip.intersects(Rect2(r.position + off, r.size))
func slider(id: String, r: Rect2, v: float, lo: float, hi: float, step := 0.0) -> float:
	hit(id, r.grow(8), ""); var u := (v - lo) / (hi - lo)
	if down and modal == layer_ and (drag == "#" + id or pressed and inside(Rect2(r.position + off, r.size).grow_individual(6, 14, 6, 14), press_at)):
		drag = "#" + id; u = clampf((ptr.x - r.position.x - off.x) / r.size.x, 0, 1); v = lerpf(lo, hi, u); if step > 0.0: v = snappedf(v, step); u = (v - lo) / (hi - lo)
	var y := r.get_center().y; rect(Rect2(r.position.x, y - 2, r.size.x, 4), Color(1, 1, 1, 0.16)); rect(Rect2(r.position.x, y - 2, r.size.x * u, 4), UI.ACC); disc(Vector2(r.position.x + r.size.x * u, y), 9.0 + 3.0 * h(id), UI.TXT); return v
func toggle(id: String, r: Rect2, v: bool) -> bool:
	if hit(id, r): v = not v
	var u := ease_(id + ".v", 1.0 if v else 0.0); var c := Color(0.2, 0.22, 0.24).lerp(UI.ACC, u); var q := Rect2(r.end.x - 58, r.get_center().y - 14, 58, 28); box(q, c, 6.0, Color(1, 1, 1, 0.12)); rect(Rect2(q.position.x + 4 + 28 * u, q.position.y + 4, 22, 20), UI.TXT.lerp(Color(0.07, 0.08, 0.04), u)); return v
func seg(id: String, r: Rect2, opts: Array, v: int, sz := 20) -> int:
	var w := r.size.x / opts.size(); box(r, Color(0.05, 0.057, 0.065, 0.9), 6.0)
	for i in opts.size():
		var q := Rect2(r.position.x + w * i, r.position.y, w, r.size.y); if hit(id + str(i), q): v = i
		var u := ease_(id + str(i) + ".v", 1.0 if v == i else 0.0); if u > 0.02: box(q.grow(-3), Color(UI.ACC, u), 5.0, Color(0, 0, 0, 0))
		tx(opts[i], q.get_center() + Vector2(0, sz * 0.35), sz, UI.TXT.lerp(Color(0.06, 0.075, 0.03), u), "cb", 1)
	return v
