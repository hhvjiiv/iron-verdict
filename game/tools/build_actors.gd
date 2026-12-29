extends SceneTree
## work=<dir> names... : skinned soldiers and the shared animation library
const BM := preload("res://tools/build_map.gd")
func _init() -> void:
	var work := ""
	for n in OS.get_cmdline_user_args():
		if n.begins_with("work="): work = n.substr(5)
		elif n == "anims": _anims(work)
		else: _actor(work, n)
	quit()
func _actor(work: String, n: String) -> void:
	var M: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work + "/" + n + ".json")); var D: Dictionary = BM.read_dict(work + "/" + n + ".bin")
	var root := Node3D.new(); root.name = n; var sk := Skeleton3D.new(); sk.name = "Skeleton3D"; root.add_child(sk); sk.owner = root; var pos := {}
	for b in M.bones:
		var i := sk.add_bone(b.name); var h := Vector3(b.head[0], b.head[1], b.head[2]); pos[b.name] = h; var o := h
		if b.parent != "": sk.set_bone_parent(i, sk.find_bone(b.parent)); o = h - (pos[b.parent] as Vector3)
		sk.set_bone_rest(i, Transform3D(Basis.IDENTITY, o)); sk.set_bone_pose_position(i, o)
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = D.v.b.to_vector3_array(); a[Mesh.ARRAY_NORMAL] = D.n.b.to_vector3_array(); a[Mesh.ARRAY_TANGENT] = D.t.b.to_float32_array(); a[Mesh.ARRAY_TEX_UV] = D.uv.b.to_vector2_array(); a[Mesh.ARRAY_TEX_UV2] = D.uv2.b.to_vector2_array(); a[Mesh.ARRAY_INDEX] = D.i.b.to_int32_array(); a[Mesh.ARRAY_BONES] = D.j.b.to_int32_array(); a[Mesh.ARRAY_WEIGHTS] = D.w.b.to_float32_array()
	var ids: PackedInt32Array = D.m.b.to_int32_array(); var c := PackedColorArray(); c.resize(ids.size())
	for i in ids.size(): c[i] = Color8(ids[i], 0, 0, 255)
	a[Mesh.ARRAY_COLOR] = c; var m := ShaderMaterial.new(); m.shader = load("res://actors/gear.gdshader"); m.set_shader_parameter("mask", load("res://actors/tex/%s.png" % n)); m.set_shader_parameter("detail", load("res://weapons/tex/detail.png")); m.set_shader_parameter("camos", load("res://weapons/tex/camos.png")); Outfit.apply(m, n if Outfit.OPERATORS.has(n) else "vanguard")
	var im := ImporterMesh.new(); im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, m, n, 0); im.generate_lods(28.0, 60.0, []); var mi := MeshInstance3D.new(); mi.name = "Body"; mi.mesh = im.get_mesh(); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; sk.add_child(mi); mi.owner = root; mi.skin = sk.create_skin_from_rest_transforms(); mi.skeleton = NodePath("..")
	var ps := PackedScene.new(); ps.pack(root); print("[actor] ", n, " tris ", M.tris, " lods ", im.get_surface_lod_count(0), " save ", ResourceSaver.save(ps, "res://actors/models/%s.scn" % n, ResourceSaver.FLAG_COMPRESS)); root.free()
func _anims(work: String) -> void:
	var M: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work + "/anims.json")); var D: Dictionary = BM.read_dict(work + "/anims.bin"); var lib := AnimationLibrary.new()
	for q in M.anims:
		var an := Animation.new(); an.length = q.dur; an.loop_mode = Animation.LOOP_LINEAR if q.loop else Animation.LOOP_NONE; var n := int(q.frames); var dt := float(q.dur) / (n - 1)
		for b in M.bones:
			var r: PackedFloat32Array = D["%s/%s" % [q.name, b]].b.to_float32_array(); var t := an.add_track(Animation.TYPE_ROTATION_3D); an.track_set_path(t, "Skeleton3D:" + b)
			for i in n: an.rotation_track_insert_key(t, i * dt, Quaternion(r[i * 4], r[i * 4 + 1], r[i * 4 + 2], r[i * 4 + 3]).normalized())
		var p: PackedVector3Array = D["%s/pos" % q.name].b.to_vector3_array(); var t2 := an.add_track(Animation.TYPE_POSITION_3D); an.track_set_path(t2, "Skeleton3D:pelvis")
		for i in n: an.position_track_insert_key(t2, i * dt, p[i])
		an.optimize(0.004, 0.004, 3); lib.add_animation(q.name, an)
	print("[anims] ", lib.get_animation_list().size(), " save ", ResourceSaver.save(lib, "res://actors/anims.res", ResourceSaver.FLAG_COMPRESS), " size ", FileAccess.get_file_as_bytes("res://actors/anims.res").size())
