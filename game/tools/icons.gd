extends Node
## Renders weapon silhouettes with soft occlusion shading for HUD and menus.
func _ready() -> void:
	var out := "res://ui/wpn"; DirAccess.make_dir_recursive_absolute(out); var vp := SubViewport.new(); vp.size = Vector2i(512, 192); vp.transparent_bg = true; vp.own_world_3d = true; vp.msaa_3d = Viewport.MSAA_8X; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(vp); var c := Camera3D.new(); c.projection = Camera3D.PROJECTION_ORTHOGONAL; c.near = 0.01; c.far = 10; vp.add_child(c); var sh := Shader.new(); sh.code = "shader_type spatial; render_mode unshaded; uniform sampler2D mask; varying vec3 n; void vertex(){ n = NORMAL; } void fragment(){ vec4 m = texture(mask, UV); float a = 0.42 + 0.58 * m.g; a *= 0.74 + 0.26 * abs(n.x); a = mix(a, 1.0, m.r * 0.5); ALBEDO = pow(vec3(a), vec3(2.2)); }"
	var ids := DB.W.keys() + ["blade", "frag", "flash", "smoke", "charge"]
	for id in ids:
		if not ResourceLoader.exists("res://weapons/models/%s.scn" % id): continue
		var g := GunModel.new(); vp.add_child(g); g.build(id, {}, ""); var lo := Vector3(9, 9, 9); var hi := -lo
		for n in g.find_children("*", "MeshInstance3D", true, false):
			var ms: MeshInstance3D = n; if not ms.visible: continue
			var m := ShaderMaterial.new(); m.shader = sh; var src: ShaderMaterial = ms.get_surface_override_material(0); m.set_shader_parameter("mask", src.get_shader_parameter("mask")); ms.material_override = m; var ab: AABB = g.global_transform.affine_inverse() * ms.global_transform * ms.get_aabb(); lo = lo.min(ab.position); hi = hi.max(ab.end)
		var mid := (lo + hi) * 0.5; c.position = Vector3(5, mid.y, mid.z); c.rotation_degrees = Vector3(0, 90, 0); c.size = maxf((hi.z - lo.z) / 512.0 * 192.0, hi.y - lo.y) * 1.06
		for _k in 4: await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s/%s.png" % [out, id]); g.queue_free(); await get_tree().process_frame
	print("icons ", ids.size()); get_tree().quit()
