class_name Icon
extends RefCounted
## Vector-drawn glyph atlas (tools/icons.py)
const M := {"fire": 0, "ads": 1, "jump": 2, "crouch": 3, "prone": 4, "slide": 5, "reload": 6, "melee": 7, "swap": 8, "use": 9, "pause": 10, "score": 11, "skull": 12, "head": 13, "uav": 14, "strike": 15, "gunship": 16, "flag": 17, "hill": 18, "bomb": 19, "shield": 20, "heart": 21, "star": 22, "lock": 23, "coin": 24, "gold": 25, "gear": 26, "play": 27, "back": 28, "chat": 29, "mic": 30, "trophy": 31, "medal": 32, "user": 33, "users": 34, "map": 35, "cart": 36, "ticket": 37, "target": 38, "chevron": 39, "helmet": 40, "pack": 41, "ammo": 42, "car": 43, "zone": 44, "chute": 45, "eye": 46, "edit": 47, "check": 48, "close": 49, "plus": 50, "wifi": 51, "clock": 52, "rifle": 53, "pistol": 54, "grenade": 55, "flash": 56, "smoke": 57, "stim": 58, "sticky": 59, "laser": 60, "info": 61, "swords": 62, "refresh": 63, "disc": 64, "arrow": 65, "me": 66, "tag": 67, "dia": 68, "diaring": 69}
static var _t: Texture2D
static func tex() -> Texture2D:
	if _t == null: _t = load("res://ui/icons.png")
	return _t
static func rect(n: String) -> Rect2: var i: int = M.get(n, 0); return Rect2((i % 10) * 128 + 1, int(i / 10.0) * 128 + 1, 126, 126)
static func draw(c: CanvasItem, n: String, at: Vector2, size: float, col := Color.WHITE) -> void: c.draw_texture_rect_region(tex(), Rect2(at - Vector2(size, size) * 0.5, Vector2(size, size)), rect(n), col)
static func disc(c: CanvasItem, at: Vector2, r: float, col: Color) -> void: draw(c, "disc", at, r * 2.1, col)
static func atlas(n: String) -> AtlasTexture: var a := AtlasTexture.new(); a.atlas = tex(); a.region = rect(n); return a
