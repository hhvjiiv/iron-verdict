extends Node3D
## viewmodel previews: op=<operator> shots=weapon:state:frac[:att=..],... states hip ads sprint or a ReloadAnim id
func _ready() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); a[kv[0]] = kv[1] if kv.size() > 1 else ""
	var m: GameMap = load("res://maps/%s/%s.scn" % [a.get("map", "kasir"), a.get("map", "kasir")]).instantiate(); add_child(m); var c := Camera3D.new(); add_child(c); c.near = 0.03; c.far = 300; c.make_current(); c.cull_mask = 0xFFFFF & ~(1 << 10); c.fov = 56
	for z in String(a.get("curl", "")).split(";", false): var e := z.split(":"); ArmRig._cache[e[0]] = PackedFloat32Array(Array(e[1].split_floats(",")))
	var p := String(a.get("cam", "-26,1.62,-3,78,-3")).split_floats(","); c.position = Vector3(p[0], p[1], p[2]); c.rotation_degrees = Vector3(p[4], -p[3], 0); m._pt = 1.0; m.update_view(c.position, 9.0); m.update_view(c.position, 9.0); var i := 0
	var vm := ViewModel.new(); c.add_child(vm); vm.set_operator(a.get("op", "vanguard"))
	for q in String(a.shots).split(","):
		var z := q.split(":"); var att := {}
		if z.size() > 3: for kv2 in z[3].split("+", false): var w := kv2.split("="); att[w[0]] = w[1]
		var st := DB.stats(z[0], att) if DB.W.has(z[0]) else {"rv": 1.0, "modes": ["semi"]}; vm.equip(z[0], att, a.get("camo", ""), st); vm.act = ""; var adsv := 1.0 if z[1] == "ads" else 0.0; var k := tan(deg_to_rad(56.0 * 0.5)) / tan(deg_to_rad(40.0 * 0.5)); ViewModel.fov_k = k; RenderingServer.global_shader_parameter_set("iv_vm_fov", k)
		for _s in 60: vm.update(0.016, {"ads": adsv, "sprint": 1.0 if z[1] == "sprint" else 0.0, "speed": 0.0, "floor": true, "time": 0.0})
		if ReloadAnim.T.has(z[1]): vm.play(z[1], 1.0); if z[1] in ["throw", "stim"]: vm._hold(z[4] if z.size() > 4 else ("stim" if z[1] == "stim" else "frag"))
		if ReloadAnim.T.has(z[1]): vm.act_t = float(z[2]); vm.update(0.0001, {"ads": 0.0, "sprint": 0.0, "speed": 0.0, "floor": true, "time": 0.0})
		for _k in 3: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/v%d.png" % [a.out, i]); i += 1
	get_tree().quit()
