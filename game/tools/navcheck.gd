extends SceneTree
## Asks the pathfinder which parts of a map bots can really reach and leave.
## usage: godot --headless --path game --script res://tools/navcheck.gd -- <map>...
func _init() -> void: _run()
func _run() -> void:
	for n in OS.get_cmdline_user_args():
		var m: Node3D = load("res://maps/%s/%s.scn" % [n, n]).instantiate(); root.add_child(m)
		var w3: RID = root.get_world_3d().navigation_map
		for _k in 30:
			await physics_frame
			if NavigationServer3D.map_get_iteration_id(w3) > 1: break
		NavigationServer3D.map_force_update(w3)
		var nr: NavigationRegion3D = m.get_node("Nav"); var nm := nr.navigation_mesh; var map := nr.get_navigation_map(); var V := nm.get_vertices(); var info: Dictionary = m.info; var home := Vector3.ZERO; var sp: Array = info.meta.spawns.a
		home = Vector3(sp[0][0], sp[0][1], sp[0][2]); var B: Array = info.bounds; var cells := {}; var tot := 0.0; var bad := 0.0
		for i in nm.get_polygon_count():
			var q := nm.get_polygon(i); var c := Vector3.ZERO; var s := 0.0
			for j in q: c += V[j] / q.size()
			for j in range(1, q.size() - 1): s += (V[q[j]] - V[q[0]]).cross(V[q[j + 1]] - V[q[0]]).length() * 0.5
			if c.x < B[0][0] + 3.0 or c.x > B[1][0] - 3.0 or c.z < B[0][2] + 3.0 or c.z > B[1][2] - 3.0: continue
			var p := NavigationServer3D.map_get_path(map, c, home, true); var ok := p.size() > 0 and p[-1].distance_to(home) < 2.0; tot += s
			if not ok: bad += s; var k := Vector3i((c / Vector3(8, 1.5, 8)).round()); var e: Array = cells.get(k, [0.0, Vector3.ZERO]); cells[k] = [e[0] + s, e[1] + c * s]
		var L := cells.values(); L.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0]); print("[nav] %s: %.0f of %.0f m2 cannot reach the spawn" % [n, bad, tot])
		for i in mini(L.size(), 12): print("    %6.1f m2 around %s" % [L[i][0], (L[i][1] / L[i][0]).snappedf(0.1)])
		m.free()
	quit()
