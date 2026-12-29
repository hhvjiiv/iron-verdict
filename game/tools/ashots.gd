extends Node3D
## actor previews: names= anims=idle:0.3,run:0.2 out= views=yaw,pitch,dist,height
func _ready() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); a[kv[0]] = kv[1] if kv.size() > 1 else ""
	var m: GameMap = load("res://maps/%s/%s.scn" % [a.get("map", "kasir"), a.get("map", "kasir")]).instantiate(); add_child(m); var c := Camera3D.new(); add_child(c); c.near = 0.02; c.far = 300; c.make_current(); c.cull_mask = 0xFFFFF & ~(1 << 10); c.fov = float(a.get("fov", "34"))
	var p := String(a.get("pos", "-21,0,0")).split_floats(","); var at := Vector3(p[0], p[1], p[2]); var lib: AnimationLibrary = load("res://actors/anims.res"); var i := 0; var x := 0.0
	for n in String(a.names).split(","):
		for q in String(a.get("anims", "idle:0.2")).split(","):
			var o: Node3D = load("res://actors/models/%s.scn" % n).instantiate(); add_child(o); o.position = at + Vector3(x, 0, 0) * 1.0; x += float(a.get("gap", "1.1")); var ap := AnimationPlayer.new(); o.add_child(ap); ap.root_node = NodePath(".."); ap.add_animation_library("", lib); var z := q.split(":")
			if z[0] != "rest": ap.play(z[0]); ap.seek(float(z[1]) if z.size() > 1 else 0.0, true); ap.pause()
	at.x += (x - float(a.get("gap", "1.1"))) * 0.5
	for v in String(a.get("views", "20,4,4.2,1.0")).split(";"):
		var f := v.split_floats(","); var t := at + Vector3(0, f[3], 0); var dir := Vector3(sin(deg_to_rad(f[0])) * cos(deg_to_rad(f[1])), sin(deg_to_rad(f[1])), -cos(deg_to_rad(f[0])) * cos(deg_to_rad(f[1]))); c.position = t + dir * f[2]; c.look_at(t); m._pt = 1.0; m.update_view(c.position, 9.0); m.update_view(c.position, 9.0)
		for _k in 4: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/a%d.png" % [a.out, i]); i += 1
	get_tree().quit()
