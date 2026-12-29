extends SceneTree
## per part triangle counts of every weapon level of detail
func _init() -> void:
	for f in DirAccess.get_files_at("res://weapons/models"):
		if not f.ends_with(".scn"): continue
		var r: Node3D = load("res://weapons/models/" + f).instantiate(); var s := f.get_basename() + ": "
		for c in r.get_children():
			if not c is MeshInstance3D: continue
			var d: Dictionary = RenderingServer.mesh_get_surface(c.mesh.get_rid(), 0); var L := PackedStringArray([str(int(d.index_count / 3))])
			for l in d.get("lods", []): L.append("%d@%.4f" % [l.index_data.size() / (2 if d.vertex_count <= 65535 else 4) / 3, l.edge_length])
			s += "%s[%s] " % [c.name, " ".join(L)]
		print(s); r.free()
	quit()
