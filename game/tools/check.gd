extends SceneTree
func _init() -> void:
	var bad := 0
	for d in ["actors", "world", "core", "ui", "ui/screens", "fx", "weapons", "net"]:
		for f in DirAccess.get_files_at("res://" + d):
			if f.ends_with(".gd"): var s: GDScript = load("res://%s/%s" % [d, f]); if s == null or not s.can_instantiate(): bad += 1; print("BAD ", d, "/", f)
	print("checked, bad=", bad); quit()
