extends SceneTree
## lists what a map draws: godot --headless --path game --script res://tools/statlist.gd -- whiteout kasir
func _init() -> void:
	for id in OS.get_cmdline_user_args():
		var f := "res://maps/%s/%s.scn" % [id, id]; if not ResourceLoader.exists(f): f = "res://maps/%s.scn" % id
		if not ResourceLoader.exists(f): print(id, " not found"); continue
		var s: Node = (load(f) as PackedScene).instantiate(); var st := s.get_node("Static"); var by := {}; var tot := [0, 0]
		for n in st.get_children():
			var ms: Mesh = null; var inst := 1
			if n is MeshInstance3D: ms = n.mesh
			elif n is MultiMeshInstance3D: ms = n.multimesh.mesh; inst = n.multimesh.instance_count
			if ms == null: continue
			for i in ms.get_surface_count():
				var ma: Material = n.material_override if n.material_override else ms.surface_get_material(i); var ar := ms.surface_get_arrays(i); var tr: int = (ar[Mesh.ARRAY_INDEX].size() if ar[Mesh.ARRAY_INDEX] else ar[Mesh.ARRAY_VERTEX].size()) / 3
				var k := "%s | %s | %s%s" % [n.get_class().substr(0, 9), String(ma.shader.resource_path).get_file() if ma is ShaderMaterial else str(ma), String(ma.resource_name) if ma else "", " vis %d-%d" % [n.visibility_range_begin, n.visibility_range_end]]; var q: Array = by.get(k, [0, 0, 0, 0]); q[0] += 1; q[1] += tr; q[2] += inst; q[3] = maxi(q[3], tr); by[k] = q; tot[0] += 1; tot[1] += tr * inst
		print("== ", id, " nodes ", st.get_child_count(), " surfaces ", tot[0], " triangles ", tot[1]); var ks := by.keys(); ks.sort_custom(func(a: String, b: String) -> bool: return by[a][0] > by[b][0])
		for k in ks: print("  %4d surfaces  %7d tris (largest %d)  %5d copies  %s" % [by[k][0], by[k][1], by[k][3], by[k][2], k])
		s.free()
	quit()
