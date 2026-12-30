extends Node3D
## screenshot harness: godot ... res://tools/shots.tscn -- map=<name> out=<dir> cams=x,y,z,yaw,pitch[,fov];...
func _ready() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); a[kv[0]] = kv[1] if kv.size() > 1 else ""
	var m: Node = load("res://maps/%s/%s.scn" % [a.map, a.map]).instantiate(); if a.has("env"): m.info.env.merge(JSON.parse_string(a.env), true) # try another look without building the map again
	add_child(m); var c := Camera3D.new(); add_child(c); c.near = 0.05; c.far = 400; c.make_current(); c.cull_mask = 0xFFFFF & ~(1 << 10); var i := 0
	var gl: Environment = m.env.environment
	if a.has("glow"): gl.glow_enabled = true; gl.glow_intensity = 0.5; gl.glow_bloom = 0.04; gl.glow_hdr_threshold = 1.0
	if a.has("neutral"): m._grade = [m._grade[0], 1.0, 0.0, 0.0]; RenderingServer.global_shader_parameter_set("iv_tint", Vector3.ONE); RenderingServer.global_shader_parameter_set("iv_shade_tint", Vector4(1, 1, 1, 0)) # no look: the base for trying out a grade
	if a.has("dbg"): RenderingServer.global_shader_parameter_set("iv_dbg", int(a.dbg))
	await get_tree().process_frame
	for q in String(a.cams).split(";"):
		var v := q.split_floats(","); c.position = Vector3(v[0], v[1], v[2]); c.rotation_degrees = Vector3(v[4], -v[3], 0); c.fov = v[5] if v.size() > 5 else 62.0; m._pt = 1.0; m.update_view(c.position, 9.0); m.update_view(c.position, 9.0)
		if a.has("neutral"): var gv := Vector4(m.exposure * float(m._grade[0]), 1, 0, 1); RenderingServer.global_shader_parameter_set("iv_grade", gv); print("exposure %d %.3f" % [i, m.exposure])
		for _k in 3: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/shot%d.png" % [a.out, i]); i += 1
	print("draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " prims ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)); get_tree().quit()
