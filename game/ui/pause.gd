extends Im
## In match menu: resume, options, loadout, scoreboard, leave.
var hud: Hud; var view := ""; var sp := SettingsPanel.new(); var ed: Control
func _ready() -> void: super(); alpha = 0.0
func on_back() -> void:
	if view != "": view = ""
	else: hud.toggle_pause()
func ui() -> void:
	alpha = ease_("a", 1.0, 16.0); draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.026, 0.032, 0.80 * alpha)); var m := hud.m; tx("PAUSED" if m.net == null else "MATCH MENU", Vector2(64, 104), 72, UI.TXT, "h"); tx("%s   /   %s" % [DB.MODES[m.mode.id].n.to_upper(), DB.MAPS[m.cfg.map].n], Vector2(66, 138), 22, UI.ACC)
	var L := [["resume", "RESUME", "play"], ["load", "LOADOUT", "rifle"], ["set", "SETTINGS", "gear"], ["quit", "LEAVE MATCH", "close"]]
	for i in L.size():
		if not btn("p" + L[i][0], Rect2(64, 176 + i * 74, 300, 62), L[i][1], i == 0, L[i][2], 27): continue
		match L[i][0]:
			"resume": hud.toggle_pause(); return
			"load": view = "load" if view != "load" else ""
			"set": view = "set" if view != "set" else ""
			"quit": _quit(); return
	var r := Rect2(410, 70, size.x - 474, size.y - 130)
	match view:
		"set": box(r, Color(0.06, 0.07, 0.08, 0.94), 12); sp.draw(self, r.grow(-22)); if sp.ask_layout: sp.ask_layout = false; ed = load("res://ui/layout_editor.gd").new(); get_parent().add_child(ed); visible = false; ed.tree_exited.connect(func() -> void: visible = true)
		"load":
			box(r, Color(0.06, 0.07, 0.08, 0.94), 12); tx("NEXT SPAWN LOADOUT", r.position + Vector2(28, 48), 28, UI.DIM); var P := Profile.d
			for i in P.loadouts.size():
				var l: Dictionary = P.loadouts[i]; var q := Rect2(r.position.x + 24, r.position.y + 70 + i * 92, r.size.x - 48, 84); if q.end.y > r.end.y - 8: break
				var on: bool = int(P.sel) == i; if hit("ld%d" % i, q): P.sel = i; hud.pc.loadout_i = i; Profile.save(); if hud.m.net: hud.m.net.request(["loadout", Profile.loadout(i)])
				box(q, Color(UI.ACC, 0.16) if on else Color(1, 1, 1, 0.04 + 0.05 * h("ld%d" % i)), 8, UI.ACC if on else UI.LINE); tx(l.name, q.position + Vector2(20, 50), 27, UI.TXT if on else UI.DIM, "cb"); img(hud.wicon(l.primary.id), Rect2(q.position.x + 210, q.position.y + 8, 190, 66)); tx(DB.W[l.primary.id].n, q.position + Vector2(420, 38), 23); tx(DB.W[l.secondary.id].n, q.position + Vector2(420, 64), 19, UI.DIM)
func _quit() -> void:
	hud.pause = null
	if hud.m.net and hud.m.net.link: hud.m.net.link.close()
	Game.goto_menu(); set_process_input(false)
