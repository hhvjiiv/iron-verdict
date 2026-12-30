extends SceneTree
## Skinning works on every corner of a mesh, however small the soldier is on screen, and once more for the shadow. This writes compact copies made
## of the detail levels the importer already produced: _mid for soldiers across the yard, _far for shadows.
## xvfb-run godot --path game --rendering-method gl_compatibility --script res://tools/lite_bodies.gd
func _init() -> void:
	for f in DirAccess.get_files_at("res://actors/models"):
		if not f.ends_with(".scn") or f.begins_with("arms"): continue
		var s: Node = (load("res://actors/models/" + f) as PackedScene).instantiate(); var b: MeshInstance3D = s.get_node("Skeleton3D/Body"); var ms: ArrayMesh = b.mesh; var raw := RenderingServer.mesh_get_surface(ms.get_rid(), 0); var lods := []
		for l in raw.lods:
			var ix := PackedInt32Array(); for k in l.index_data.size() / 2: ix.append((l.index_data as PackedByteArray).decode_u16(k * 2))
			lods.append([l.edge_length, ix])
		_write(ms, lods, func(n: int) -> bool: return n <= 6500, f.get_basename() + "_mid"); _write(ms, lods, func(n: int) -> bool: return n <= 2900, f.get_basename() + "_far"); s.free()
	quit()
func _write(ms: ArrayMesh, lods: Array, fits: Callable, to: String) -> void:
	var use := lods.filter(func(l: Array) -> bool: return fits.call(l[1].size() / 3)); var src := ms.surface_get_arrays(0); var n: int = src[Mesh.ARRAY_VERTEX].size(); var at := PackedInt32Array(); at.resize(n); at.fill(-1); var pick := PackedInt32Array()
	for l in use: for v in l[1]: if at[v] < 0: at[v] = pick.size(); pick.append(v)
	var a := []; a.resize(Mesh.ARRAY_MAX)
	for k in Mesh.ARRAY_MAX:
		if src[k] == null or k == Mesh.ARRAY_INDEX: continue
		var w: int = src[k].size() / n; var o: Variant = src[k].duplicate(); o.resize(pick.size() * w)
		for i in pick.size(): for j in w: o[i * w + j] = src[k][pick[i] * w + j]
		a[k] = o
	var lists := {}
	for i in use.size():
		var q := PackedInt32Array(); for v in use[i][1]: q.append(at[v])
		if i == 0: a[Mesh.ARRAY_INDEX] = q
		else: lists[use[i][0]] = q
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], lists, ms.surface_get_format(0) & ~((1 << Mesh.ARRAY_MAX) - 1) & ~Mesh.ARRAY_FLAG_USE_DYNAMIC_UPDATE); m.custom_aabb = ms.custom_aabb
	print("%s: %d points instead of %d, %d triangles, %d further levels, %s" % [to, pick.size(), n, a[Mesh.ARRAY_INDEX].size() / 3, lists.size(), error_string(ResourceSaver.save(m, "res://actors/models/%s.res" % to, ResourceSaver.FLAG_COMPRESS))])
