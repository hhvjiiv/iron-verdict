extends Node
## A soldier falls in front of the camera and is back in the match after three seconds: the body has to stay, fade at five and leave nothing behind.
## godot --path game --fixed-fps 60 res://tools/bodytest.tscn -- map=proving out=<dir>
var m: Match; var out := ""; var t := 0.0; var v: Pawn; var n := 0; var most := 0; var cost: Array = []
func _shot(k: String) -> void:
	RenderingServer.render_loop_enabled = true # needs --fixed-fps
	for i in 3: await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image(); im.save_png("%s/%s.png" % [out, k]); RenderingServer.render_loop_enabled = false
func _wait(s: float) -> void: var e := m.time + s; while m.time < e: await get_tree().physics_frame
func _figs() -> Array: return [m.views.size(), m.bodies.size(), m.bodies.filter(func(b: PawnView) -> bool: return b.visible).size(), m.get_children().filter(func(c: Node) -> bool: return c is PawnView).size()]
func _ready() -> void:
	var a: Dictionary = Game.args; out = a.get("out", "user://"); Game.start({"map": a.get("map", "proving"), "mode": "tdm", "diff": "regular", "warmup": 0.2})
	while Game.match_ == null or Game.busy: await get_tree().process_frame
	m = Game.match_; RenderingServer.render_loop_enabled = false
	while m.state != "live": await get_tree().physics_frame
	for b in m.bots.values(): b.idle = true
	await _wait(1.0); var e := m.pawns.values().filter(func(p: Pawn) -> bool: return m.enemies(m.me, p)); v = e[0]; print("figures at the start [soldiers, bodies, visible bodies, all] ", _figs())
	var at := v.global_position; var d := Vector3.ZERO
	for i in 16: var q := Vector3(sin(i * TAU / 16), 0, cos(i * TAU / 16)) * 4.5; if m.los(at + Vector3(0, 1.5, 0), at + q * 1.2 + Vector3(0, 1.5, 0)) and m.los(at + q + Vector3(0, 1, 0), at + q + Vector3(0, 0.1, 0)): d = q; break
	m.me.global_position = at + d; m.player.yaw = atan2(d.x, d.z); m.player.pitch = -0.22; await _wait(0.6); await _shot("0_alive")
	m.hurt(v, m.me, 500.0, 1, "raven", m.me.global_position); var t0 := m.time; await _wait(1.5); await _shot("1_after_1.5s")
	while not v.alive: await get_tree().physics_frame
	print("back in the match after %.1f s, %.0f m away. figures %s" % [m.time - t0, v.global_position.distance_to(at), _figs()]); v.global_position = at + d.rotated(Vector3.UP, 1.0) * 6.0
	await _wait(0.3); await _shot("2_owner_is_back"); await _wait(maxf(0.0, 5.45 - (m.time - t0))); await _shot("3_fading"); await _wait(1.2); await _shot("4_gone"); print("figures afterwards ", _figs())
	for r in 14: # everybody falls again and again
		for p in e: if p.alive and (r + p.id) % 2: m.hurt(p, m.me, 500.0, 1, "raven", m.me.global_position)
		await _wait(1.7); var f := _figs(); most = maxi(most, f[2])
	print("after many deaths ", _figs(), " most bodies at once ", most); await _wait(7.0); print("seven seconds later ", _figs()); get_tree().quit()
