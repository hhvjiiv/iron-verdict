extends Node
## Headless endurance checks, started with `soak=chaos` or `soak=play` next to match= and map=.
## chaos: ten pawns run, jump, climb and slide at random and try to leave the map (at=x,y,z starts them all in one suspicious corner). play: normal bots, reports any that stay stuck.
var mode := "play"; var t := 0.0; var len_ := 120.0; var out := {}; var hist := {}; var stuck := {}; var far := {}; var rng := RandomNumberGenerator.new(); var checked := false; var deaths := 0; var plan := {}
func _ready() -> void: mode = Game.args.soak; len_ = float(Game.args.get("len", "120")); rng.seed = int(Game.args.get("seed", "7"))
func _spawns(m: Match) -> void:
	checked = true; var bad := []; var nav := m.get_world_3d().navigation_map; var cap := CapsuleShape3D.new(); cap.radius = 0.32; cap.height = 1.74; var q := PhysicsShapeQueryParameters3D.new(); q.shape = cap; q.collision_mask = 1 | 2 | 4 | 8
	for k in m.map.info.meta.spawns:
		for s in m.map.info.meta.spawns[k]:
			var p := Vector3(s[0], s[1], s[2]); q.transform = Transform3D(Basis(), p + Vector3(0, 0.93, 0)); var hit := m.space.intersect_shape(q, 2); var n := NavigationServer3D.map_get_closest_point(nav, p); var d := Vector2(n.x - p.x, n.z - p.z).length()
			var fr := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.5, 0), p - Vector3(0, 1.0, 0), 1); var g := m.space.intersect_ray(fr); if hit.is_empty() and d <= 0.6 and not g.is_empty(): continue
			var fix := ""
			for i in 160: # nearest free spot
				var w := p + Vector3(cos(i * 2.4), 0, sin(i * 2.4)) * sqrt(i / 160.0) * 2.4; var wn := NavigationServer3D.map_get_closest_point(nav, w); w.y = wn.y if absf(wn.y - w.y) < 0.45 else w.y; q.transform = Transform3D(Basis(), w + Vector3(0, 0.93, 0))
				if m.space.intersect_shape(q, 1).is_empty() and Vector2(wn.x - w.x, wn.z - w.z).length() < 0.05 and absf(wn.y - w.y) < 0.3: fix = str(w.snappedf(0.05)); break
			bad.append("%s%s blocked=%d nav=%.1fm floor=%s try %s" % [k, s, hit.size(), d, not g.is_empty(), fix])
	print("[soak] %s spawns bad: %s" % [m.cfg.map, bad if bad.size() else "none"])
func _physics_process(dt: float) -> void:
	var m := Game.match_; if m == null or m.state == "warmup": return
	if m.state == "end": t = len_ + 1.0
	if not checked and m.time > 1.0: _spawns(m)
	if t == 0.0 and Game.args.has("at"): var at := String(Game.args.at).split_floats(","); for id in m.bots: (m.bots[id] as BotBrain).p.global_position = Vector3(at[0], at[1], at[2]) + Vector3(rng.randf_range(-0.1, 0.1), 0, rng.randf_range(-0.1, 0.1))
	t += dt; var B: Array = m.map.info.bounds
	for id in m.bots:
		var b: BotBrain = m.bots[id]; var p := b.p; if not p.alive: hist.erase(id); continue
		var g := p.global_position
		if g.x < B[0][0] - 0.4 or g.x > B[1][0] + 0.4 or g.z < B[0][2] - 0.4 or g.z > B[1][2] + 0.4 or g.y < -2.0: var k := "%d,%d,%d" % [roundi(g.x / 2.0) * 2, roundi(g.y), roundi(g.z / 2.0) * 2]; if not out.has(k): out[k] = plan.get(id, {}).get("from", Vector3.ZERO).snappedf(0.1)
		if mode == "chaos":
			p.protect = 5.0; p.hp = 100.0; if not b.hook.is_valid(): b.hook = _wild
			if out.size() and g.y < -2.0: m.respawn(p)
			var ck := Vector3i((g / 3.0).round()); far[ck] = far.get(ck, 0) + 1
			if not hist.has(id): hist[id] = [g, 0.0]
			var hc: Array = hist[id]; hc[1] += dt
			if g.distance_to(hc[0]) > 2.6: hist[id] = [g, 0.0]
			elif hc[1] > 14.0:
				var kt := "%.1f,%.1f,%.1f" % [g.x, g.y, g.z]
				if not stuck.has(kt): print("[why] %s on floor %s, stance %d, speed %.2f" % [kt, p.floor_, p.stance, p.vel.length()])
				stuck[kt] = stuck.get(kt, 0) + 1; m.respawn(p); hist.erase(id)
		else:
			if not hist.has(id): hist[id] = [g, 0.0]
			var h: Array = hist[id]; h[1] += dt
			if g.distance_to(h[0]) > 0.5 or b.target or m.mode.hold(b) or b.goal == Vector3.INF or g.distance_to(b.goal) < 2.0 or p.rel_t > 0.0: hist[id] = [g, 0.0]
			elif h[1] > 4.0: var k := "%.0f,%.0f,%.0f" % [g.x, g.y, g.z]; stuck[k] = stuck.get(k, 0) + 1; if stuck[k] == 1: print("[why] %s at %s goal %s path %d/%d next %s v=%.1f stance=%d reach=%.1f" % [p.pname, g.snappedf(0.1), b.goal.snappedf(0.1), b.pi, b.path.size(), b.path[mini(b.pi, b.path.size() - 1)].snappedf(0.1) if b.path.size() else "-", p.vel.length(), p.stance, b.path[-1].distance_to(b.goal) if b.path.size() else -1.0]); hist[id] = [g, 0.0]
	if t > len_:
		var ks := 0; var tk := [0, 0]; for p in m.pawns.values(): ks += p.kills; tk[p.team & 1] += p.kills
		print("[soak] %s %s %.0fs left the map at: %s" % [m.cfg.map, mode, t, out if out.size() else "nowhere"], "  trapped: %s" % [stuck if stuck.size() else "nobody"] if mode == "chaos" else "  stuck: %s  eliminations %d %s score %s" % [stuck if stuck.size() else "nobody", ks, tk, m.mode.score], "  cells reached %d" % far.size() if mode == "chaos" else ""); get_tree().quit()
func _wild(b: BotBrain, dt: float) -> void:
	var id := b.p.id; var s: Dictionary = plan.get(id, {"t": 0.0, "yaw": 0.0, "from": Vector3.ZERO}); s.t -= dt
	if s.t <= 0.0: s.t = rng.randf_range(0.4, 3.2); s.yaw = rng.randf_range(-PI, PI); s.from = b.p.global_position
	plan[id] = s; b.cmd.yaw = s.yaw; b.cmd.pitch = rng.randf_range(-0.3, 0.6); b.cmd.mz = 1.0; b.cmd.mx = 0.0; b.cmd.b = Cmd.SPRINT; if rng.randf() < 0.30: b.cmd.b |= Cmd.JUMP
	if rng.randf() < 0.02: b.cmd.b |= Cmd.CROUCH
