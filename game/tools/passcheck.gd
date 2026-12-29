extends SceneTree
## Walks a standing player through every doorway, both ways, and asks for a bot path through it and up every staircase.
## usage: python3 tools/passages.py <map> > /tmp/p.json; godot --headless --path game --script res://tools/passcheck.gd -- /tmp/p.json
func _init() -> void: _run()
var sp: PhysicsDirectSpaceState3D
func floor_at(p: Vector3) -> float:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.9, 0), p - Vector3(0, 0.6, 0), 1 | 8); q.hit_back_faces = false; var h := sp.intersect_ray(q); return h.position.y if h else p.y
func _run() -> void:
	var D: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0])); var n: String = D.keys()[0]
	var m: Node3D = load("res://maps/%s/%s.scn" % [n, n]).instantiate(); root.add_child(m); var nav := root.get_world_3d().navigation_map
	for _k in 30:
		await physics_frame
		if NavigationServer3D.map_get_iteration_id(nav) > 1: break
	NavigationServer3D.map_force_update(nav); sp = root.get_world_3d().direct_space_state; var c := CapsuleShape3D.new(); c.radius = 0.32; c.height = 1.74; var bad := 0
	for d in D[n].doors:
		var a := Vector3(d[0][0], d[0][1], d[0][2]); var b := Vector3(d[1][0], d[1][1], d[1][2]); a.y = floor_at(a); b.y = floor_at(b); var why := []
		for w in [[a, b], [b, a]]: # step by step with a short climb allowed, the way a pawn moves
			var p: Vector3 = w[0]; var stuck := false
			for i in range(1, 9):
				var t: Vector3 = w[0].lerp(w[1], i / 8.0); t.y = floor_at(Vector3(t.x, p.y, t.z)); var q := PhysicsShapeQueryParameters3D.new(); q.shape = c; q.collision_mask = 1 | 4 | 8; q.transform = Transform3D(Basis(), Vector3(p.x, maxf(p.y, t.y) + 0.87 + 0.06, p.z)); q.motion = Vector3(t.x - p.x, 0, t.z - p.z)
				if t.y - p.y > 0.5 or sp.cast_motion(q)[0] < 0.95: stuck = true; q.transform.origin += q.motion; q.motion = Vector3.ZERO; var o := sp.intersect_shape(q, 2); why.append("%s at %s" % [o[0].collider.name if o.size() else "a ledge", t.snappedf(0.1)]); break
				p = t
		var np := NavigationServer3D.map_get_path(nav, a, b, true); var ok := np.size() > 0 and np[-1].distance_to(b) < 0.9; var ln := 0.0
		for i in range(1, np.size()): ln += np[i].distance_to(np[i - 1])
		if why.size() or not ok or ln > 7.0: bad += 1; print("  door %s: %s, bots %s" % [((a + b) * 0.5).snappedf(0.1), "players stopped by " + ", ".join(why) if why.size() else "players pass", ("take a detour of %.0f m" % ln if ln > 7.0 else "pass") if ok else "cannot pass"])
	for d in D[n].stairs:
		var a := Vector3(d[0][0], d[0][1], d[0][2]); var b := Vector3(d[1][0], d[1][1], d[1][2]); a.y = floor_at(a); b.y = floor_at(b); var np := NavigationServer3D.map_get_path(nav, a, b, true); var ln := 0.0; var short := np[-1].distance_to(b) if np.size() else 99.0
		for i in range(1, np.size()): ln += np[i].distance_to(np[i - 1])
		if short > 1.2 or ln > a.distance_to(b) * 2.0: bad += 1; print("  stairs %s to %s: bots %s" % [a.snappedf(0.1), b.snappedf(0.1), "end %.1f m short at %s" % [short, np[-1].snappedf(0.1) if np.size() else Vector3.ZERO] if short > 1.2 else "take a detour of %.0f m" % ln])
	print("[pass] %s: %d doorways, %d stairs, %d problems" % [n, D[n].doors.size(), D[n].stairs.size(), bad]); quit()
