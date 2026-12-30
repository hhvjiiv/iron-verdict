extends Node
## Compares what a player's game showed with where everybody really was. Both sides log with trace=1.
## godot --headless --path game res://tools/tracecheck.tscn -- server=<log> client=<log> map=<id>
## phantom: a soldier is drawn who is dead or somewhere else. missing: an enemy in plain view is not drawn.
## Older games are told that hidden enemies stand deep below the map (NetSession._park): those are left out here.
const FAR := 2.0; const PARTS := [[0.0, 0.0], [0.0, -0.45], [0.32, -0.40], [-0.32, -0.40], [0.0, -0.90], [0.0, -1.42]] # sideways, below the eyes
var S: Array = []; var C: Array = []
func _read(f: String, tag: String) -> Array:
	var o: Array = []; var x := FileAccess.open(f, FileAccess.READ)
	while not x.eof_reached():
		var l := x.get_line(); var i := l.find(tag); if i < 0: continue
		var q := l.substr(i + 4).split(" "); if q.size() < (2 if tag == "TRS " else 3): continue
		var d := {}; for e in q[-1].split(";", false): var v := e.split_floats(","); if v.size() == 9: d[int(v[0])] = v
		o.append([float(q[0]), d, q[1].split_floats(",") if tag == "TRC " else null])
	return o
func _truth(t: float, id: int, k: int) -> Array: # [alive, position, eye, speed] between two log lines
	var a: Array = S[k]; var b: Array = S[k + 1]; if not a[1].has(id) or not b[1].has(id): return []
	var p: PackedFloat64Array = a[1][id]; var q: PackedFloat64Array = b[1][id]; var u := clampf((t - a[0]) / maxf(0.001, b[0] - a[0]), 0, 1); var A := Vector3(p[4], p[5], p[6]); var B := Vector3(q[4], q[5], q[6]); return [p[2] > 0.5 and q[2] > 0.5, A.lerp(B, u) if A.distance_to(B) < 3.0 else B, lerpf(p[7], q[7], u), q[8]]
## a death or a respawn is on the screen at once while everything else is shown a moment late, so what happens within the next 0.4 s counts as known
func _soon(t: float, id: int, k: int) -> Array:
	var o: Array = []
	for j in 9:
		var u := t + 0.05 * j; var i := k; while i < S.size() - 2 and S[i + 1][0] < u: i += 1
		var r := _truth(u, id, i); if r.size(): o.append(r)
	return o
func _ready() -> void:
	var a: Dictionary = Game.args; S = _read(a.server, "TRS "); C = _read(a.client, "TRC "); var map: Node3D = load("res://maps/%s/%s.scn" % [a.map, a.map]).instantiate(); add_child(map); await get_tree().physics_frame; await get_tree().physics_frame; var sp := map.get_world_3d().direct_space_state
	var ph := {}; var ms := {}; var k := 0; var play := 0.0; var phs := 0.0; var phv := 0.0; var mis := 0.0; var run := 0.0; var worst := 0.0; var eps: Array = []; var mep: Array = []; var sh := 0.0; var en := 0.0
	for i in range(1, C.size()):
		var t: float = C[i][0]; var dt := clampf(t - float(C[i - 1][0]), 0.0, 0.2); var me: PackedFloat64Array = C[i][2]; if me[1] < 0.5: continue
		while k < S.size() - 2 and S[k + 1][0] < t: k += 1
		if k >= S.size() - 2 or S[k][0] > t or not C[i][1].has(int(me[0])): continue
		play += dt; var mt: float = C[i][1][int(me[0])][1]; var eye := Vector3(me[2], me[3], me[4]); var fw := Vector3(me[5], me[6], me[7])
		for id in C[i][1]:
			if id == int(me[0]): continue
			var c: PackedFloat64Array = C[i][1][id]; var r := _truth(t, id, k); if r.is_empty(): continue
			var shown := c[3] > 0.5; var at := Vector3(c[4], c[5], c[6]); var tp: Vector3 = r[1]; var enemy := c[1] != mt; if enemy: en += dt; sh += dt if shown else 0.0
			var next := _soon(t, id, k); var bad: bool = shown and at.y > -8.0 and next.all(func(q: Array) -> bool: return not q[0] or at.distance_to(q[1]) > FAR); var see := func(p: Vector3, e: float) -> bool:
				var s := (p - eye).cross(Vector3.UP).normalized()
				for q in PARTS: var h := p + s * float(q[0]) + Vector3(0, maxf(0.12, e + float(q[1])), 0); if sp.intersect_ray(PhysicsRayQueryParameters3D.create(eye, h, 1)).is_empty(): return true
				return false
			if bad:
				phs += dt; var v: bool = fw.angle_to(at + Vector3(0, 1, 0) - eye) < deg_to_rad(50) and see.call(at, c[7]); if v: phv += dt
				if c[8] > 0.4: run += dt
				if not ph.has(id): ph[id] = [t, at, tp, c[8], 0.0]
				ph[id][4] += dt if v else 0.0
			elif ph.has(id): eps.append([id, t - ph[id][0]] + ph[id].slice(1)); ph.erase(id)
			var gone: bool = enemy and next.all(func(q: Array) -> bool: return q[0]) and not shown and see.call(tp, r[2]) and fw.angle_to(tp + Vector3(0, 1, 0) - eye) < deg_to_rad(50)
			if gone: mis += dt; ms[id] = ms.get(id, 0.0) + dt; worst = maxf(worst, ms[id])
			elif ms.has(id): mep.append([snappedf(ms[id], 0.01), snappedf(eye.distance_to(tp), 1)]); ms.erase(id)
	for id in ph: eps.append([id, -1.0] + ph[id].slice(1))
	eps.sort_custom(func(x: Array, y: Array) -> bool: return absf(x[1]) > absf(y[1])); mep.sort(); mep.reverse()
	print("CHECK %s: alive %.0f s | phantoms: %d, together %.1f s (%.1f s running on the spot), in the player's view %.1f s | enemies in view but not drawn: %d times, together %.2f s, longest %.2f s | enemies known %.0f %% of the time" % [a.client.get_file(), play, eps.size(), phs, run, phv, mep.size(), mis, worst, 100.0 * sh / maxf(0.01, en)])
	for e in eps.slice(0, 5): print("   phantom: soldier %d for %.1f s, drawn at %s, really at %s, moving %.1f m/s, in view %.1f s" % [e[0], e[1], e[2].snappedf(0.1), e[3].snappedf(0.1), e[4], e[5]])
	print("   missing [s, m]: ", mep.slice(0, 8)); get_tree().quit()
