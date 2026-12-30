extends Node
## Does the server hide an enemy whom a player should see? Every bot of a match gets the screen of a player with ordinary delay.
## godot --headless --fixed-fps 60 --path game res://tools/vistest.tscn -- map=kasir mode=tdm secs=60
const PARTS := [[0.0, 0.0], [0.0, -0.45], [0.32, -0.40], [-0.32, -0.40], [0.0, -0.90], [0.0, -1.42]] # sideways, below the eyes
const AGE := 0.14; const RTT := 0.08; const LATE := 0.18      # what such a player sees of others is this much behind his own place
class Sink extends NetLink:
	var ids := {}
	func send(_p: int, b: PackedByteArray, _r := true) -> void:
		if b[0] != NetSession.SNAP: return
		ids = {}; for i in b[48]: ids[b.decode_u16(49 + i * 17)] = true
class Probe extends NetSession:
	var cost := 0; var calls := 0; var look: Callable
	func send_snapshots() -> void: var t := Time.get_ticks_usec(); super(); cost += Time.get_ticks_usec() - t; calls += 1; look.call()
var ns := Probe.new(); var log_: Array = []; var m: Match; var gone := {}; var seen := 0.0; var miss := 0.0; var known := 0.0; var all := 0.0; var eps: Array = []; var last := {}; var ends := 60.0; var free := 0.0
func _ready() -> void:
	var a: Dictionary = Game.args; ends = float(a.get("secs", "60")); Game.args["soak_"] = 1; Game.start({"map": a.get("map", "kasir"), "mode": a.get("mode", "tdm"), "diff": "regular", "warmup": 0.5})
	while Game.match_ == null or Game.busy: await get_tree().process_frame
	m = Game.match_; ns.host = true; ns.m = m; ns.look = _look; m.net = ns
	for p in m.pawns.values():
		if p.local: continue
		var c := NetSession.Client.new(); c.link = Sink.new(); c.ok = true; c.pawn = p; c.set("fog", true); c.set("age", AGE); c.rtt = RTT; ns.clients["x%d" % p.id] = c
func _look() -> void:
	if m.state != "live": return
	var now := {"t": m.time, "sent": {}, "at": {}}
	for c in ns.clients.values(): now.sent[c.pawn.id] = c.link.ids
	for p in m.pawns.values(): now.at[p.id] = [p.global_position, p.eye, p.alive, p.vel.length()]
	log_.append(now); if log_.size() > 12: log_.pop_front()
	var i := log_.size() - 1; while i >= 0 and m.time - float(log_[i].t) < LATE - 0.001: i -= 1
	if i < 5: return
	var S: Dictionary = log_[i]; var sp := m.space
	for c in ns.clients.values():
		var p: Pawn = c.pawn; if not p.alive or m.time - float(p.get_meta("born", -9.0)) < 0.0: continue
		var eye := p.eye_pos(); var fw := p.aim_dir()
		for v in m.pawns.values():
			if not m.enemies(p, v) or not S.at[v.id][2] or not v.alive or v.protect > 0.0: continue
			var e: Array = S.at[v.id]; var key: int = p.id * 1000 + int(v.id); all += 0.05
			# on the screen: sent lately, or already here although it is not due yet
			var shown := false; for j in range(maxi(0, i - 4), mini(log_.size(), i + 2)): shown = shown or log_[j].sent[p.id].has(v.id)
			known += 0.05 if log_[i].sent[p.id].has(v.id) else 0.0
			var real := false
			if fw.angle_to(e[0] + Vector3(0, 1, 0) - eye) < deg_to_rad(50):
				var s: Vector3 = (e[0] - eye).cross(Vector3.UP).normalized()
				for q in PARTS: if sp.intersect_ray(PhysicsRayQueryParameters3D.create(eye, e[0] + s * float(q[0]) + Vector3(0, maxf(0.12, e[1] + float(q[1])), 0), 1)).is_empty(): real = true; break
			if real: seen += 0.05
			if real and not shown: miss += 0.05; gone[key] = gone.get(key, 0.0) + 0.05; last[key] = eye.distance_to(e[0])
			elif gone.has(key): eps.append([snappedf(gone[key], 0.01), roundi(last[key])]); gone.erase(key)
func _process(_d: float) -> void:
	if m == null or m.state != "live": return
	free += _d; if free < ends: return
	for k in gone: eps.append([snappedf(gone[k], 0.01), roundi(last[k])])
	eps.sort(); eps.reverse(); var n := func(x: float) -> int: return eps.filter(func(e: Array) -> bool: return e[0] >= x - 0.001).size()
	print("SIGHT %s: enemies in view %.0f s | hidden meanwhile %.2f s = %.3f %% | late by 0.05 s: %d, 0.1 s: %d, 0.15 s: %d, 0.2 s and more: %d | sent %.0f %% of the time | %.2f ms per snapshot for %d players | worst [s, m] %s" % [m.cfg.map, seen, miss, 100.0 * miss / maxf(seen, 0.01), n.call(0.05), n.call(0.1), n.call(0.15), n.call(0.2), 100.0 * known / maxf(all, 0.01), ns.cost / 1000.0 / maxi(1, ns.calls), ns.clients.size(), eps.slice(0, 6)]); get_tree().quit()
