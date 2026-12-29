class_name UI
extends RefCounted
## Shared look: graphite surfaces, warm white type, one acid lime accent. Blue is always friendly, red is always hostile.
const BG := Color(0.043, 0.051, 0.059); const PANEL := Color(0.075, 0.086, 0.098, 0.92); const LINE := Color(1, 1, 1, 0.10); const TXT := Color(0.945, 0.935, 0.905); const DIM := Color(0.945, 0.935, 0.905, 0.58); const ACC := Color(0.83, 1.0, 0.23); const FRIEND := Color(0.33, 0.70, 1.0); const FOE := Color(1.0, 0.29, 0.22); const GOLD := Color(1.0, 0.80, 0.35)
static var _f := {}
static func font(n := "c") -> Font:
	if not _f.has(n): _f[n] = load("res://ui/fonts/" + {"c": "BarlowCondensed-SemiBold", "cb": "BarlowCondensed-Bold", "cx": "BarlowCondensed-ExtraBold", "cm": "BarlowCondensed-Medium", "b": "Barlow-Medium", "bs": "Barlow-SemiBold", "h": "BigShoulders-Black", "hb": "BigShoulders-ExtraBold"}[n] + ".ttf")
	return _f[n]
static func text(c: CanvasItem, s: String, at: Vector2, size: int, col := TXT, f := "c", al := 0, shadow := true) -> float:
	## al: 0 left, 1 centre, 2 right. `at` is the baseline
	var ft := font(f); var w := ft.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x; var p := at - Vector2(w * 0.5 * al, 0); if shadow: c.draw_string(ft, p + Vector2(0, maxf(1.0, size * 0.05)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0, 0, 0, 0.55 * col.a))
	c.draw_string(ft, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col); return w
static func cut(r: Rect2, k: float) -> PackedVector2Array: ## panel with two clipped corners
	return PackedVector2Array([r.position + Vector2(k, 0), Vector2(r.end.x, r.position.y), Vector2(r.end.x, r.end.y - k), r.end - Vector2(k, 0), Vector2(r.position.x, r.end.y), r.position + Vector2(0, k)])
static func panel(c: CanvasItem, r: Rect2, col := PANEL, k := 8.0, edge := LINE) -> void:
	var p := cut(r, k); c.draw_colored_polygon(p, col); if edge.a > 0.0: p.append(p[0]); c.draw_polyline(p, edge, 1.0, true)
static func bar(c: CanvasItem, r: Rect2, v: float, col: Color, back := Color(0, 0, 0, 0.45)) -> void:
	c.draw_rect(r, back); if v > 0.0: c.draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(v, 0, 1), r.size.y)), col)
static func mmss(t: float) -> String: var s := maxi(0, ceili(t)); return "%d:%02d" % [int(s / 60.0), s % 60]
static func num(n: int) -> String:
	var s := str(absi(n)); var o := ""; while s.length() > 3: o = "," + s.right(3) + o; s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + o
