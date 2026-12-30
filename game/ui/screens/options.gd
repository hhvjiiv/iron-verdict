extends RefCounted
var sp := SettingsPanel.new()
func draw(m: Menu, b: Rect2) -> void:
	m.tx("SETTINGS", b.position + Vector2(0, 40), 50, UI.TXT, "h"); var r := Rect2(b.position.x, b.position.y + 62, minf(b.size.x, 1040), m.size.y - b.position.y - 92); m.box(r, Color(0.06, 0.07, 0.08, 0.92), 12); sp.draw(m, r.grow(-20)); var x := r.end.x + 24; var w := b.end.x - x
	if sp.ask_layout: sp.ask_layout = false; m.layout_ed = load("res://ui/layout_editor.gd").new(); m.get_parent().add_child(m.layout_ed); m.visible = false; m.layout_ed.tree_exited.connect(func() -> void: m.visible = true)
	if w < 220.0: return
	m.box(Rect2(x, r.position.y, w, 300), Color(0.06, 0.07, 0.08, 0.92), 12)
	if m.btn("op.cr", Rect2(x, r.position.y + 312, w, 48), "CREDITS", false, "star", 21): m.popup([["gear", "GODOT ENGINE", "MIT licence, godotengine.org"], ["star", "POLY HAVEN, MESH2MOTION", "Scans and motion, CC0"], ["user", "MICROSOFT ROCKETBOX", "Soldier models, MIT licence, Copyright (c) 2020 Microsoft"], ["mic", "OPENGAMEART, KOKORO", "CC0 recordings and synthesised voices"], ["edit", "BARLOW, BIG SHOULDERS, PERMANENT MARKER", "Typefaces, OFL 1.1 and Apache 2.0"]])
	m.tx("ACCOUNT", Vector2(x + 20, r.position.y + 40), 22, UI.DIM); m.tx(Profile.d.name, Vector2(x + 20, r.position.y + 80), 30, UI.TXT, "cb"); m.tx("ID " + String(Profile.d.uid).left(8).to_upper(), Vector2(x + 20, r.position.y + 106), 17, UI.DIM, "cm")
	if m.btn("op.name", Rect2(x + 20, r.position.y + 124, w - 40, 48), "CHANGE NAME", false, "edit", 21): m.ask("Operator name", Profile.d.name, 16, func(s: String) -> void: Profile.d.name = NetSession.clean_name(s); Profile.save(); Online.rename(Profile.d.name))
	if m.btn("op.srv", Rect2(x + 20, r.position.y + 180, w - 40, 48), "SERVER", false, "wifi", 21): m.ask("Matchmaking address", Settings.server(), 120, func(s: String) -> void: Settings.set_v("server", s); Online.close(); Online.open(true))
	m.tx({"on": "Connected", "connecting": "Connecting", "off": "Offline" if Settings.server() != "" else "No server set, playing with AI operators"}[Online.state], Vector2(x + 20, r.position.y + 258), 18, UI.ACC if Online.on() else UI.DIM, "b"); m.tx(Settings.server().left(int(w / 9.5)), Vector2(x + 20, r.position.y + 280), 15, UI.DIM, "b")
