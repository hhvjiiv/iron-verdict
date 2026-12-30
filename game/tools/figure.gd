extends Node3D
## Close-ups of an operator in the light of the lobby: godot --fixed-fps 60 res://tools/figure.tscn -- out=<dir> ops=vanguard gun=raven low=1 gun=salute:.5 shows a movement instead of a weapon, views=yaw,pitch,distance,height,fov;... at=l|r looks at that hand, curl=guard:21 numbers;... tries other finger poses
func _ready() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); a[kv[0]] = kv[1] if kv.size() > 1 else ""
	DirAccess.make_dir_recursive_absolute(a.out); var map: GameMap = load("res://maps/lobby/lobby.scn").instantiate(); add_child(map); var c := Camera3D.new(); c.near = 0.03; c.far = 320.0; c.cull_mask = 0xFFFFF & ~((1 << 10) | (1 << 11)); add_child(c); c.make_current(); map.update_view(Vector3(3, 1.4, 0), 9.0)
	var sh := SunShadow.new(); add_child(sh); sh.setup(map.v3(map.info.sun_dir), 2, 2048, 14.0)
	RenderingServer.global_shader_parameter_set("iv_l0p", Vector4(2.9, 2.35, 2.1, 1.0 / 30.0)); RenderingServer.global_shader_parameter_set("iv_l0c", Vector3(2.7, 2.25, 1.75)); RenderingServer.global_shader_parameter_set("iv_l1p", Vector4(2.2, 2.4, -2.6, 1.0 / 20.0)); RenderingServer.global_shader_parameter_set("iv_l1c", Vector3(0.5, 0.75, 1.1))
	if a.has("carry"): var q := String(a.carry).split_floats(","); BodyRig.carry = [Vector3(q[0], q[1], q[2]), Vector3(q[3], q[4], q[5]), Vector3(q[6], q[7], q[8])]
	if a.has("pole"): var q := String(a.pole).split_floats(","); BodyRig.pole_l = [Vector3(q[0], q[1], q[2]), Vector3(q[0], q[1], q[2])]
	if a.has("rpole"): var q := String(a.rpole).split_floats(","); BodyRig.pole_r = [Vector3(q[0], q[1], q[2]), Vector3(q[0], q[1], q[2])]
	for z in String(a.get("curl", "")).split(";", false): var e := z.split(":"); ArmRig._cache[e[0]] = PackedFloat32Array(Array(e[1].split_floats(",")))
	var low := float(a.get("low", "1")); var guns := String(a.get("gun", "raven")).split(",")
	var att := {}; for z in String(a.get("att", "")).split(",", false): att[z.get_slice("=", 0) if "=" in z else z.get_slice(":", 0)] = z.get_slice("=", 1) if "=" in z else z.get_slice(":", 1)
	for o in String(a.get("ops", "vanguard")).split(","): for g in guns:
		var f := Stage.Figure.new(); add_child(f); f.rotation.y = -PI * 0.5 + 0.16; var move := ":" in g; f.dress(o, {"id": "raven" if move else g, "att": att, "camo": ""}); f.low = low
		RenderingServer.render_loop_enabled = false # needs --fixed-fps: the pose settles without drawing
		for _k in int(a.get("settle", "70")): f.rig.low = low; f.rig.pitch = float(a.get("pitch", "0")); await get_tree().process_frame
		if low < 0.5: f.rig.aim_w = 1.0
		if move: f.set_process(false); f.rig.arms_w = 0.0; f.rig.aim_w = 0.0; f.gun.visible = false; f.ap.play(g.get_slice(":", 0), 0.0); f.ap.seek(f.ap.current_animation_length * float(g.get_slice(":", 1)), true); await get_tree().process_frame
		if a.has("reload"): f.rig.reload = 1.0; f.rig.reload_u = float(a.reload); f.set_process(false)
		if a.has("wrist"): # how far each wrist is bent, and each elbow
			var l := ["%s %s low %.0f" % [o, g, low]]; var sk2: Skeleton3D = f.rig.rr.sk; var see := func() -> void: # the bent pose only exists while the skeleton is updated
				if l.size() < 2: for r: ArmRig in [f.rig.rr, f.rig.rl]: var u := sk2.get_bone_global_pose(r.up).origin; var e := sk2.get_bone_global_pose(r.lo).origin; var h := sk2.get_bone_global_pose(r.hand); l.append("  %s wrist %3.0f elbow %3.0f" % [r.side, rad_to_deg((h.origin - e).angle_to(h.basis * r.f0)), rad_to_deg((e - u).angle_to(h.origin - e))])
			sk2.skeleton_updated.connect(see); await get_tree().process_frame; await get_tree().process_frame; print("".join(l))
		sh.update(Vector3(0, 0.5, 0)); RenderingServer.render_loop_enabled = true; var i := 0
		for v in String(a.get("views", "9,2,4.2,1.0,30")).split(";"):
			var q := v.split_floats(","); var t := Vector3(0, q[3], 0); if a.has("at"): t = f.rig.gun.global_transform * GunModel.v(f.rig.gun.sock.get("hand" if a.at == "l" else "grip", [0, 0, 0]))
			var d := Basis(Vector3.UP, f.rotation.y) * Vector3(sin(deg_to_rad(q[0])) * cos(deg_to_rad(q[1])), sin(deg_to_rad(q[1])), -cos(deg_to_rad(q[0])) * cos(deg_to_rad(q[1]))); if q.size() > 5: t += Basis(Vector3.UP, f.rotation.y) * Vector3(q[5], 0, q[6])
			c.fov = q[4]; c.look_at_from_position(t + d * q[2], t); map.update_view(c.position, 0.1)
			for _k in 3: await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s_%s_%d.png" % [a.out, o, g.replace(":", "_"), i]); i += 1
		f.queue_free(); await get_tree().process_frame
	get_tree().quit()
