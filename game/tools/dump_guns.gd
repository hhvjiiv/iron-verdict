extends SceneTree
## out=<dir> : every weapon as plain triangles in its own space, part by part, with its hand points. Input of tools/grips.py
func _init() -> void:
	var out := ""; for a in OS.get_cmdline_user_args(): if a.begins_with("out="): out = a.substr(4)
	var all := {}
	for f in DirAccess.get_files_at("res://weapons/models"):
		var id := f.get_basename(); var m: Node3D = (load("res://weapons/models/" + f) as PackedScene).instantiate(); var s: Dictionary = m.get_meta("sock", {}); var parts := {}; var buf := PackedFloat32Array()
		for c in m.get_children():
			if not c is MeshInstance3D: continue
			var v0 := buf.size() / 9
			for i in c.mesh.get_surface_count():
				var a: Array = c.mesh.surface_get_arrays(i); var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
				for k in a[Mesh.ARRAY_INDEX]: var p: Vector3 = c.transform * v[k]; buf.append(p.x); buf.append(p.y); buf.append(p.z)
			parts[c.name] = [v0, buf.size() / 9]
		var h := FileAccess.open(out + "/" + id + ".bin", FileAccess.WRITE); h.store_buffer(buf.to_byte_array()); h.close(); all[id] = {"sock": s, "parts": parts}; m.free()
	var j := FileAccess.open(out + "/guns.json", FileAccess.WRITE); j.store_string(JSON.stringify(all)); j.close(); print("[guns] ", all.size()); quit()
