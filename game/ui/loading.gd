extends CanvasLayer
## Match loading screen. Warms shaders and resources while it is up so the first firefight does not hitch.
var cfg := {}; var c: Control; var p := 0.0; var shown := 0.0; var art: Texture2D; var tip := ""; var t := 0.0
const TIPS := ["Counter the climb: drag down gently while firing long bursts.", "Sprint, then crouch, to slide through a doorway.", "Suppressed weapons keep you off the enemy radar.", "Swapping to your sidearm is faster than reloading.", "Shoot through wood, sheet metal and plaster. Concrete stops almost everything.", "Two operators on a flag capture it faster than one.", "Smoke blocks bot vision too.", "Aim before you turn the corner, not after.", "Kill streaks reset when you die. Spend them early.", "Crouch or go prone to cut recoil."]
func _ready() -> void:
	layer = 60; c = Control.new(); c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); c.draw.connect(_draw_it); add_child(c); tip = TIPS.pick_random(); var f := "res://ui/maps/%s.jpg" % cfg.map; if ResourceLoader.exists(f): art = load(f)
func _process(dt: float) -> void: t += dt; shown = move_toward(shown, p, dt * 1.8); c.queue_redraw()
func _draw_it() -> void:
	var s := c.size; c.draw_rect(Rect2(Vector2.ZERO, s), UI.BG); if art: var k := maxf(s.x / art.get_width(), s.y / art.get_height()) * (1.04 + 0.02 * sin(t * 0.2)); var z := art.get_size() * k; c.draw_texture_rect(art, Rect2((s - z) * 0.5, z), false, Color(0.82, 0.82, 0.82))
	c.draw_polygon(PackedVector2Array([Vector2(0, s.y * 0.45), Vector2(s.x, s.y * 0.45), s, Vector2(0, s.y)]), PackedColorArray([Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0.02, 0.025, 0.03, 0.96), Color(0.02, 0.025, 0.03, 0.96)])); var M: Dictionary = DB.MAPS[cfg.map]; var O: Dictionary = DB.MODES[cfg.mode]; var y := s.y - 150
	UI.text(c, M.n, Vector2(56, y), 84, UI.TXT, "h"); UI.text(c, "%s   /   %s" % [O.n.to_upper(), M.e.to_upper()], Vector2(58, y + 34), 24, UI.ACC, "c"); UI.text(c, tip, Vector2(58, y + 82), 21, UI.DIM, "b"); c.draw_rect(Rect2(58, s.y - 40, s.x - 116, 5), Color(1, 1, 1, 0.14)); c.draw_rect(Rect2(58, s.y - 40, (s.x - 116) * shown, 5), UI.ACC); UI.text(c, "%d%%" % int(shown * 100), Vector2(s.x - 58, s.y - 52), 22, UI.TXT, "cb", 2)
func preload_match(k: Dictionary) -> bool:
	if not Packs.has(k.map):
		tip = "Downloading map data for the first visit"; var st := [false, false]; var job := func() -> void: st[1] = await Packs.ensure(k.map); st[0] = true
		job.call(); while not st[0]: p = 0.55 * Packs.progress; await get_tree().process_frame
		if not st[1]: return false
		tip = TIPS.pick_random()
	var L: Array = ["res://maps/%s/%s.scn" % [k.map, k.map], "res://actors/anims.res", "res://actors/models/arms_%s.scn" % Outfit.OPERATORS.get(Profile.d.op, Outfit.OPERATORS["vanguard"]).model, "res://fx/atlas.png"]; for o in Outfit.OPERATORS.values(): L.append("res://actors/models/%s.scn" % o.model)
	for w in DB.W: if ResourceLoader.exists("res://weapons/models/%s.scn" % w): L.append("res://weapons/models/%s.scn" % w)
	var hold: Array = []; var threads := not OS.has_feature("web")
	for i in L.size():
		if threads: ResourceLoader.load_threaded_request(L[i]); while ResourceLoader.load_threaded_get_status(L[i]) == ResourceLoader.THREAD_LOAD_IN_PROGRESS: await get_tree().process_frame
		hold.append(ResourceLoader.load_threaded_get(L[i]) if threads else load(L[i])); p = maxf(p, 0.55 + 0.30 * (i + 1.0) / L.size()); if not threads and i % 2 == 0: await get_tree().process_frame
	Game.set_meta("hold", hold); p = 0.9; await get_tree().process_frame; return true
func done() -> void:
	p = 1.0
	for i in 10: await get_tree().process_frame
	await get_tree().create_timer(0.35).timeout; var tw := create_tween(); tw.tween_property(c, "modulate:a", 0.0, 0.35); await tw.finished; queue_free()
