extends Node
## Operator portraits for the store and social screens
func _ready() -> void:
	DirAccess.make_dir_recursive_absolute("res://ui/ops"); var map: GameMap = load("res://maps/lobby/lobby.scn").instantiate(); add_child(map); map.update_view(Vector3(2, 1.6, 0), 9.0); var vp := SubViewport.new(); vp.size = Vector2i(560, 760); vp.transparent_bg = true; vp.own_world_3d = true; vp.msaa_3d = Viewport.MSAA_8X; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(vp); var c := Camera3D.new(); c.fov = 30; c.cull_mask = 1; vp.add_child(c);  RenderingServer.global_shader_parameter_set("iv_l0p", Vector4(2.9, 2.35, 2.1, 1.0 / 30.0)); RenderingServer.global_shader_parameter_set("iv_l0c", Vector3(3.6, 3.0, 2.4)); RenderingServer.global_shader_parameter_set("iv_l1p", Vector4(-1.4, 2.4, -1.6, 1.0 / 20.0)); RenderingServer.global_shader_parameter_set("iv_l1c", Vector3(1.6, 2.4, 3.6))
	for k in Outfit.OPERATORS:
		var f := Stage.Figure.new(); vp.add_child(f); f.position = Vector3.ZERO; f.rotation.y = -PI * 0.5 + 0.35; f.dress(k, {"id": {"vanguard": "raven", "spectre": "wasp", "crimson": "volk", "warlord": "rampart", "recon": "sentinel", "frost": "longbow"}[k], "att": {}, "camo": ""}); f.rig.low = 1.0
		for _k in 30: await get_tree().process_frame
		var h := f.sk.global_transform * f.sk.get_bone_global_pose(f.sk.find_bone("head")).origin; c.look_at_from_position(Vector3(2.62, 1.60, h.z + 0.40), Vector3(0, 1.535, h.z + 0.02)) # face and shoulders in the middle: the shop crops to wide cards
		for _k in 3: await RenderingServer.frame_post_draw
		var im := vp.get_texture().get_image(); im.convert(Image.FORMAT_RGBA8)
		for y in range(550, im.get_height()): # no hard cut at the hips: the picture fades out below
			var u := 1.0 - smoothstep(550.0, 700.0, float(y)); for x in im.get_width(): var q := im.get_pixel(x, y); if q.a > 0.0: im.set_pixel(x, y, Color(q.r, q.g, q.b, q.a * u))
		im.save_png("res://ui/ops/%s.png" % k); f.queue_free(); await get_tree().process_frame
	print("portraits ok"); get_tree().quit()
