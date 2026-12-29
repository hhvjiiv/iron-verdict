class_name SettingsPanel
extends RefCounted
## Options shared by the main menu and the pause screen.
const TABS := ["CONTROLS", "GRAPHICS", "AUDIO", "GAMEPLAY"]
var tab := 0; var ask_layout := false
func draw(im: Im, r: Rect2) -> void:
	var S := Settings; var x := r.position.x; var y := r.position.y; tab = im.seg("set.tab", Rect2(x, y, r.size.x, 48), TABS, tab, 22); var body := Rect2(x, y + 62, r.size.x, r.size.y - 62); var rows: Array = []
	match tab:
		0: rows = [["s", "sens", "Look sensitivity", 0.2, 3.0], ["s", "sens_ads", "Aim sensitivity", 0.2, 2.0], ["s", "sens_scope", "Scope sensitivity", 0.1, 2.0], ["t", "accel", "Swipe acceleration"], ["s", "assist", "Aim assist strength", 0.0, 1.0], ["t", "assist_on", "Aim assist"], ["t", "autofire", "Auto fire when on target"], ["t", "ads_hold", "Hold to aim"], ["t", "sprint_auto", "Auto sprint"], ["o", "gyro", "Gyroscope", ["OFF", "AIMING", "ALWAYS"]], ["s", "gyro_sens", "Gyro sensitivity", 0.2, 3.0], ["s", "pad_sens", "Controller sensitivity", 0.2, 3.0], ["t", "invert", "Invert vertical look"], ["t", "haptics", "Vibration"], ["b", "layout", "Customise touch layout"]]
		1: rows = [["o", "gfx", "Quality", ["LOW", "MEDIUM", "HIGH", "ULTRA"]], ["f", "fps", "Frame rate limit", [60, 90, 120]], ["s", "scale", "Resolution scale", 0.5, 1.0], ["t", "adaptive", "Adaptive resolution"], ["s", "fov", "Field of view", 50.0, 72.0], ["s", "shake", "Camera shake", 0.0, 1.0], ["t", "fps_show", "Show frame rate"]]
		2: rows = [["s", "vol_master", "Master", 0.0, 1.0], ["s", "vol_sfx", "Effects", 0.0, 1.0], ["s", "vol_music", "Music", 0.0, 1.0], ["s", "vol_voice", "Announcer and voice", 0.0, 1.0], ["s", "vol_ui", "Interface", 0.0, 1.0], ["s", "hit_vol", "Hit marker", 0.0, 1.0], ["t", "voice", "Team voice chat"], ["t", "ptt", "Push to talk"]]
		3: rows = [["t", "radar_rot", "Rotating radar"], ["t", "names", "Name tags"], ["t", "dmg_nums", "Damage numbers"], ["t", "blood", "Blood effects"], ["s", "hud_alpha", "HUD opacity", 0.3, 1.0]]
	im.scroll("set.%d" % tab, body, rows.size() * 58.0, func() -> void: _rows(im, rows, body))
	if im.st.get("dirty", 0.0) > 0.5 and not im.down: im.st["dirty"] = 0.0; S.save()
func _rows(im: Im, rows: Array, r: Rect2) -> void:
	var S := Settings; var x := r.position.x
	for i in rows.size():
		var q: Array = rows[i]; var ry := r.position.y + i * 58.0; if not im.seen(Rect2(x, ry, r.size.x, 58)): continue
		if i % 2 == 0: im.rect(Rect2(x, ry, r.size.x, 54), Color(1, 1, 1, 0.025))
		im.tx(q[2], Vector2(x + 16, ry + 36), 23, UI.TXT, "c"); var cx := x + r.size.x * 0.46; var cw := r.size.x * 0.54 - 16; var k: String = q[1]
		match q[0]:
			"s":
				var v: float = im.slider("set." + k, Rect2(cx, ry + 10, cw - 84, 34), float(S.v[k]), q[3], q[4]); im.tx(("%d" % roundi(v)) if q[4] > 10.0 else "%d%%" % roundi(v * 100), Vector2(x + r.size.x - 16, ry + 36), 22, UI.DIM, "cb", 2)
				if absf(v - float(S.v[k])) > 0.0005: S.v[k] = v; S.apply(k); im.st["dirty"] = 1.0
			"t":
				var v: bool = im.toggle("set." + k, Rect2(cx, ry, cw, 54), S.v[k]); if v != S.v[k]: S.set_v(k, v)
			"o":
				var v: int = im.seg("set." + k, Rect2(cx, ry + 7, cw, 40), q[3], int(S.v[k]), 19); if v != int(S.v[k]): S.set_v(k, v)
			"f":
				var cur: int = maxi(0, (q[3] as Array).find(int(S.v[k]))); var v: int = im.seg("set." + k, Rect2(cx, ry + 7, cw, 40), q[3].map(func(n: int) -> String: return "%d FPS" % n), cur, 19); if v != cur: S.set_v(k, q[3][v])
			"b":
				if im.btn("set." + k, Rect2(cx, ry + 6, cw, 42), "OPEN EDITOR", false, "edit", 21): ask_layout = true
