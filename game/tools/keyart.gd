extends Node3D
## Poster render from live game assets: godot res://tools/keyart.tscn -- out=<png> map=<name> cam=x,y,z,yaw,pitch,fov
func _ready() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1); a[kv[0]] = kv[1] if kv.size() > 1 else ""
	var map: GameMap = load("res://maps/%s/%s.scn" % [a.map, a.map]).instantiate(); add_child(map)
	var v := String(a.cam).split_floats(","); var c := Camera3D.new(); c.near = 0.05; c.far = 400.0; c.cull_mask = 0xFFFFF & ~((1 << 10) | (1 << 11)); add_child(c); c.position = Vector3(v[0], v[1], v[2]); c.rotation_degrees = Vector3(v[4], -v[3], 0); c.fov = v[5]; c.make_current()
	var f := -Vector3(c.global_basis.z.x, 0, c.global_basis.z.z).normalized(); var r := c.global_basis.x; var g := Vector3(c.position.x, 0, c.position.z)
	# ahead, right, turn from facing the camera, operator, weapon, attachments, camo, weapon lowered 0..1, aim pitch
	var L := [[2.35, 0.78, -26.0, "vanguard", "raven", {"optic": "o_holo", "muzzle": "m_comp"}, "", 1.0, 0.0], [4.3, 2.05, -14.0, "spectre", "sentinel", {"optic": "o_marksman", "muzzle": "m_suppressor"}, "", 0.0, 0.02], [5.2, 0.50, -30.0, "recon", "viper", {"optic": "o_reddot"}, "", 0.0, 0.0]]
	var figs := []
	for q in L:
		var s := Stage.Figure.new(); add_child(s); s.position = g + f * q[0] + r * q[1]; s.rotation.y = atan2(f.x, f.z) + PI + PI + deg_to_rad(q[2]); s.dress(q[3], {"id": q[4], "att": q[5], "camo": q[6]}); s.low = q[7]; figs.append([s, q]); s.mat.set_shader_parameter("fill", 0.30)
	var ct := Contact.make(4); add_child(ct); var sh := SunShadow.new(); add_child(sh); sh.setup(map.v3(map.info.sun_dir), 2, 4096, 26.0); map.glow(true)
	var gp := Vector4(0, 0, 0, 0); var key := g + r * 2.6 + f * 0.6 + Vector3(0, 2.6, 0); var rim := g - r * 2.2 + f * 5.2 + Vector3(0, 2.4, 0)
	RenderingServer.global_shader_parameter_set("iv_l0p", Vector4(key.x, key.y, key.z, 1.0 / 40.0)); RenderingServer.global_shader_parameter_set("iv_l0c", Vector3(3.2, 2.5, 1.7) * float(a.get("key", "1"))); RenderingServer.global_shader_parameter_set("iv_l1p", Vector4(rim.x, rim.y, rim.z, 1.0 / 30.0)); RenderingServer.global_shader_parameter_set("iv_l1c", Vector3(1.6, 1.9, 2.4) * float(a.get("rim", "1")))
	RenderingServer.render_loop_enabled = false # needs --fixed-fps: poses settle without drawing
	for i in 40:
		for q in figs: q[0].rig.aim_w = 1.0; q[0].rig.arms_w = 1.0; q[0].rig.low = q[1][7]; q[0].rig.pitch = q[1][8]; if q[0].gun: q[0].gun.visible = true
		map.update_view(c.position, 0.3); sh.update(g + f * 4.0)
		await get_tree().process_frame
	ct.begin(); for q in figs: ct.body(q[0].rig, q[0].global_position, Vector3.UP, 1.0)
	ct.finish(); RenderingServer.render_loop_enabled = true
	for k in 3: await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a.out); get_tree().quit()
