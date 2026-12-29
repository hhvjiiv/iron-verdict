extends SceneTree
## Turns tools/arsenal.py output into res://weapons/models/<name>.scn. args: work=<dir> names...
const BM := preload("res://tools/build_map.gd")
func _init() -> void:
	var work := ""; DirAccess.make_dir_recursive_absolute("res://weapons/models")
	for n in OS.get_cmdline_user_args():
		if n.begins_with("work="): work = n.substr(5); continue
		_build(work, n)
	quit()
func _build(work: String, n: String) -> void:
	var M: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work + "/" + n + ".json")); var D: Dictionary = BM.read_dict(work + "/" + n + ".bin")
	var m := ShaderMaterial.new(); m.shader = load("res://weapons/weapon.gdshader"); m.set_shader_parameter("mask", load("res://weapons/tex/%s.png" % n)); m.set_shader_parameter("detail", load("res://weapons/tex/detail.png")); m.set_shader_parameter("camos", load("res://weapons/tex/camos.png")); WeaponSkin.apply(m)
	var root := Node3D.new(); root.name = n; var tot := 0
	for g in M.groups:
		var k: String = g[0] + "_"; var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = D[k + "v"].b.to_vector3_array(); a[Mesh.ARRAY_NORMAL] = D[k + "n"].b.to_vector3_array(); a[Mesh.ARRAY_TANGENT] = D[k + "t"].b.to_float32_array(); a[Mesh.ARRAY_TEX_UV] = D[k + "uv"].b.to_vector2_array(); a[Mesh.ARRAY_INDEX] = D[k + "i"].b.to_int32_array()
		var ids: PackedInt32Array = D[k + "m"].b.to_int32_array(); var c := PackedColorArray(); c.resize(ids.size())
		for i in ids.size(): c[i] = Color8(ids[i], 0, 0, 255)
		a[Mesh.ARRAY_COLOR] = c; var im := ImporterMesh.new(); im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, m, g[0], Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES); im.generate_lods(35.0, 60.0, []); var mi := MeshInstance3D.new(); mi.name = g[0]; mi.mesh = im.get_mesh(); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; root.add_child(mi); mi.owner = root; tot += int(g[1])
	if FileAccess.file_exists(work + "/" + n + ".world.bin"):
		var W: Dictionary = BM.read_dict(work + "/" + n + ".world.bin"); var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = W.v.b.to_vector3_array(); a[Mesh.ARRAY_NORMAL] = W.n.b.to_vector3_array(); a[Mesh.ARRAY_TANGENT] = W.t.b.to_float32_array(); a[Mesh.ARRAY_TEX_UV] = W.uv.b.to_vector2_array(); a[Mesh.ARRAY_INDEX] = W.i0.b.to_int32_array()
		var ids: PackedInt32Array = W.m.b.to_int32_array(); var c := PackedColorArray(); c.resize(ids.size())
		for i in ids.size(): c[i] = Color8(ids[i], 0, 0, 255)
		a[Mesh.ARRAY_COLOR] = c; var er: PackedFloat32Array = W.err.b.to_float32_array(); var lods := {}
		for i in range(1, er.size()): lods[er[i]] = W["i%d" % i].b.to_int32_array()
		var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], lods, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES); am.surface_set_material(0, m); root.set_meta("world", am)
	M.erase("groups"); root.set_meta("sock", M.sock); root.set_meta("info", M); var ps := PackedScene.new(); ps.pack(root); var e := ResourceSaver.save(ps, "res://weapons/models/%s.scn" % n, ResourceSaver.FLAG_COMPRESS); print("[weapon] ", n, " tris ", tot, " save ", e); root.free()
