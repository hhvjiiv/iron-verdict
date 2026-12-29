extends Node3D
## weapon previews in real map light: names=a,b out=dir [pos=x,y,z] [camo=id] [view=yaw,pitch,dist]
func _ready() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); a[kv[0]] = kv[1] if kv.size() > 1 else ""
	var m: GameMap = load("res://maps/%s/%s.scn" % [a.get("map", "kasir"), a.get("map", "kasir")]).instantiate(); add_child(m); var c := Camera3D.new(); add_child(c); c.near = 0.01; c.far = 300; c.make_current(); c.cull_mask = 0xFFFFF & ~(1 << 10); c.fov = 32
	var p := String(a.get("pos", "-21,1.6,0")).split_floats(","); var at := Vector3(p[0], p[1], p[2])
	for n in String(a.names).split(","):
		var w: Node3D = load("res://weapons/models/%s.scn" % n).instantiate(); add_child(w); w.position = at; var inf: Dictionary = w.get_meta("info"); var mid := (Vector3(inf.lo[0], inf.lo[1], inf.lo[2]) + Vector3(inf.hi[0], inf.hi[1], inf.hi[2])) * 0.5; w.position -= mid
		if a.has("camo"):
			for q in w.get_children(): if q is MeshInstance3D: q.mesh.surface_get_material(0).set_shader_parameter("camo", WeaponSkin.camo_index(a.camo))
		var i := 0
		for v in String(a.get("views", "90,4,1.55;28,12,1.2")).split(";"):
			var f := v.split_floats(","); var d := f[2] * maxf(0.55, (float(inf.hi[2]) - float(inf.lo[2])) / 0.85); var dir := Vector3(sin(deg_to_rad(f[0])) * cos(deg_to_rad(f[1])), sin(deg_to_rad(f[1])), -cos(deg_to_rad(f[0])) * cos(deg_to_rad(f[1]))); c.position = at + dir * d; c.look_at(at); m._pt = 1.0; m.update_view(c.position, 9.0); m.update_view(c.position, 9.0)
			for _k in 3: await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s_%d.png" % [a.out, n, i]); i += 1
		w.queue_free()
	get_tree().quit()
