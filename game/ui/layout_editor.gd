extends Im
## Drag, scale and fade every touch control. Saved per device.
var sel := "fire"; var grab := ""; var goff := Vector2.ZERO
func on_back() -> void: _close()
func _close() -> void: Settings.save(); queue_free()
func ui() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.05, 0.06, 0.07, 0.94)); for i in range(0, int(size.x), 80): draw_line(Vector2(i, 0), Vector2(i, size.y), Color(1, 1, 1, 0.03))
	for i in range(0, int(size.y), 80): draw_line(Vector2(0, i), Vector2(size.x, i), Color(1, 1, 1, 0.03))
	var bar := Rect2(size.x * 0.5 - 330, 16, 660, 118); if pressed and not bar.has_point(press_at): var best := 1e9; for id in TouchLayer.DEF: var d: Array = TouchLayer.spec(id); var l: float = TouchLayer.place(d, size).distance_to(press_at); if l < d[3] * 1.2 and l < best: best = l; grab = id; sel = id; goff = TouchLayer.place(d, size) - press_at
	if not down: grab = ""
	if grab != "": var c := (ptr + goff).clamp(Vector2(24, 24), size - Vector2(24, 24)); c = c.snapped(Vector2(4, 4)); var a: String = TouchLayer.DEF[grab][0]; var o: Vector2 = c - TouchLayer.place([a, 0, 0], size); var L := _entry(grab); L.x = o.x; L.y = o.y
	for id in TouchLayer.DEF:
		var d: Array = TouchLayer.spec(id); var p: Vector2 = TouchLayer.place(d, size); var on: bool = id == sel; draw_circle(p, d[3], Color(UI.ACC, 0.18) if on else Color(1, 1, 1, 0.07)); draw_arc(p, d[3], 0, TAU, 40, UI.ACC if on else Color(1, 1, 1, 0.45 * float(d[6])), 2.0, true)
		if d[4] != "": Icon.draw(self, d[4], p, d[3] * 1.1, Color(1, 1, 1, float(d[6])))
		else: UI.text(self, "MOVE", p + Vector2(0, 8), 22, UI.DIM, "c", 1)
	box(bar, Color(0.08, 0.092, 0.105, 0.98), 10); var e: Dictionary = Settings.v.layout.get(sel, {}); tx(sel.to_upper(), Vector2(bar.position.x + 20, bar.position.y + 40), 26, UI.ACC, "cb"); tx("SIZE", Vector2(bar.position.x + 150, bar.position.y + 38), 19, UI.DIM); var s := slider("le.s", Rect2(bar.position.x + 200, bar.position.y + 14, 150, 34), float(e.get("s", 1.0)), 0.6, 1.8); tx("OPACITY", Vector2(bar.position.x + 372, bar.position.y + 38), 19, UI.DIM); var a := slider("le.a", Rect2(bar.position.x + 446, bar.position.y + 14, 190, 34), float(e.get("a", 1.0)), 0.15, 1.0)
	if absf(s - float(e.get("s", 1.0))) > 0.001 or absf(a - float(e.get("a", 1.0))) > 0.001: var q := _entry(sel); q.s = s; q.a = a
	if btn("le.r", Rect2(bar.position.x + 20, bar.position.y + 62, 190, 44), "RESET ALL", false, "refresh", 21): Settings.v.layout = {}
	if btn("le.d", Rect2(bar.end.x - 210, bar.position.y + 62, 190, 44), "DONE", true, "check", 22): _close()
	tx("Drag any control to move it", Vector2(size.x * 0.5, bar.position.y + 90), 18, UI.DIM, "b", 1)
func _entry(id: String) -> Dictionary:
	if not Settings.v.layout.has(id): var d: Array = TouchLayer.DEF[id]; Settings.v.layout[id] = {"x": d[1], "y": d[2], "s": 1.0, "a": 1.0}
	return Settings.v.layout[id]
