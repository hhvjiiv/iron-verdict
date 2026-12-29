extends Node
## Operator portraits for the store and social screens
func _ready() -> void:
	DirAccess.make_dir_recursive_absolute("res://ui/ops"); var map: GameMap = load("res://maps/lobby/lobby.scn").instantiate(); add_child(map); map.update_view(Vector3(2, 1.6, 0), 9.0); var vp := SubViewport.new(); vp.size = Vector2i(560, 760); vp.transparent_bg = true; vp.own_world_3d = true; vp.msaa_3d = Viewport.MSAA_8X; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(vp); var c := Camera3D.new(); c.fov = 30; c.cull_mask = 1; vp.add_child(c); c.position = Vector3(3.0, 1.42, 0.45); c.look_at_from_position(c.position, Vector3(0, 1.30, 0.02)); RenderingServer.global_shader_parameter_set("iv_l0p", Vector4(2.9, 2.35, 2.1, 1.0 / 30.0)); RenderingServer.global_shader_parameter_set("iv_l0c", Vector3(3.6, 3.0, 2.4)); RenderingServer.global_shader_parameter_set("iv_l1p", Vector4(-1.4, 2.4, -1.6, 1.0 / 20.0)); RenderingServer.global_shader_parameter_set("iv_l1c", Vector3(1.6, 2.4, 3.6))
	for k in Outfit.OPERATORS:
		var f := Stage.Figure.new(); vp.add_child(f); f.position = Vector3.ZERO; f.rotation.y = -PI * 0.5 + 0.35; f.dress(k, {"id": {"vanguard": "raven", "spectre": "wasp", "crimson": "volk", "warlord": "rampart", "recon": "sentinel", "frost": "longbow"}[k], "att": {}, "camo": ""}); f.rig.low = 0.0; f.rig.pitch = -0.08
		for _k in 30: await get_tree().process_frame
		await RenderingServer.frame_post_draw; vp.get_texture().get_image().save_png("res://ui/ops/%s.png" % k); f.queue_free(); await get_tree().process_frame
	print("portraits ok"); get_tree().quit()
