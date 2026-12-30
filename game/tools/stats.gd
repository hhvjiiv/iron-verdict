extends Node3D
## geometry budget report: godot res://tools/stats.tscn -- map=<name> cam=x,y,z,yaw,pitch
func _ready() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); a[kv[0]] = kv[1] if kv.size() > 1 else ""
	var m: Node = load("res://maps/%s/%s.scn" % [a.map, a.map]).instantiate(); add_child(m); var c := Camera3D.new(); add_child(c); c.near = 0.05; c.far = 420; c.make_current(); c.cull_mask = 0xFFFFF & ~((1 << 10) | (1 << 11)); c.fov = 58.0
	var v := String(a.cam).split_floats(","); c.position = Vector3(v[0], v[1], v[2]); c.rotation_degrees = Vector3(v[4], -v[3], 0); var kinds := {}
	for n in m.get_node("Static").get_children(): var k: String = String(n.name).split("_")[0]; if not kinds.has(k): kinds[k] = []
	for n in m.get_node("Static").get_children(): kinds[String(n.name).split("_")[0]].append(n)
	for th in [1.0, 2.0, 3.0]:
		get_viewport().mesh_lod_threshold = th; var line := "%s lod %.0f total %s" % [a.map, th, await _m()]
		for k in kinds:
			for q in kinds: for n in kinds[q]: n.visible = q == k
			line += "  %s %s" % [k, await _m()]
		for q in kinds: for n in kinds[q]: n.visible = true
		print(line)
	m.visible = false; var base: Array = await _n()
	for o in ["vanguard", "crimson", "spectre", "warlord", "recon", "frost"]:
		var s: Node3D = load("res://actors/models/%s.scn" % o).instantiate(); add_child(s); var l: String = o
		for d in [2.0, 6.0, 12.0, 25.0, 45.0]:
			s.global_position = c.global_position - c.global_basis.z * d - Vector3(0, 1, 0)
			for th in [1.0, 3.0]: get_viewport().mesh_lod_threshold = th; var r: Array = await _n(); l += "  %dm/%d %.1fk" % [d, th, (r[1] - base[1]) / 1000.0]
		print(l); s.free()
	for w in ["raven", "rampart", "longbow", "o_holo", "arms_vanguard"]:
		var s: Node3D = load("res://%s/models/%s.scn" % ["actors" if w.begins_with("arms") else "weapons", w]).instantiate(); add_child(s); var l: String = w
		for d in [0.6, 2.0, 6.0, 12.0, 25.0]: s.global_position = c.global_position - c.global_basis.z * d; get_viewport().mesh_lod_threshold = 1.0; var r: Array = await _n(); l += "  %.1fm %.1fk" % [d, (r[1] - base[1]) / 1000.0]
		print(l); s.free()
	get_tree().quit()
func _n() -> Array:
	for i in 3: await RenderingServer.frame_post_draw
	return [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)]
func _m() -> String: var r: Array = await _n(); return "%d/%dk" % [r[0], r[1] / 1000]
