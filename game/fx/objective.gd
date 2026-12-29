class_name ObjectiveFx
extends Node3D
## World side presentation of objectives: capture rings, flags, the rotating hill, bomb sites and the charge itself.
var m: Match; var rings := {}; var flags := {}; var bomb: Node3D; var beep := 0.0; var t := 0.0; var blink: MeshInstance3D
func setup(mm: Match) -> void: m = mm
func _wall(sz: Vector2, box: bool) -> MeshInstance3D:
	var n := MeshInstance3D.new(); var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var pts: Array = []
	if box:
		for c in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1)]: pts.append(c * sz)
	else: for i in 49: var a := i * TAU / 48.0; pts.append(Vector2(cos(a), sin(a)) * sz.x)
	var d := 0.0
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]; var b: Vector2 = pts[i + 1]; var e := d + a.distance_to(b)
		for q in [[a, 0.0, d], [b, 0.0, e], [b, 1.0, e], [a, 0.0, d], [b, 1.0, e], [a, 1.0, d]]: st.set_uv(Vector2(q[2], q[1])); st.add_vertex(Vector3(q[0].x, q[1] * 0.9 + 0.02, q[0].y))
		d = e
	n.mesh = st.commit(); var mt := ShaderMaterial.new(); mt.shader = load("res://fx/zone.gdshader"); mt.render_priority = 4; n.material_override = mt; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return n
func _flag() -> Node3D:
	var n := Node3D.new(); var p := MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = 0.025; c.bottom_radius = 0.035; c.height = 3.6; c.radial_segments = 8; c.rings = 0; p.mesh = c; p.position.y = 1.8; var mt := ShaderMaterial.new(); mt.shader = load("res://fx/item.gdshader"); mt.set_shader_parameter("col", Color(0.42, 0.43, 0.45)); p.material_override = mt; n.add_child(p)
	var f := MeshInstance3D.new(); f.name = "cloth"; var pm := PlaneMesh.new(); pm.size = Vector2(1.5, 0.9); pm.subdivide_width = 14; pm.subdivide_depth = 4; pm.orientation = PlaneMesh.FACE_Z; f.mesh = pm; f.position = Vector3(0.78, 3.08, 0); var fm := ShaderMaterial.new(); fm.shader = load("res://fx/flag.gdshader"); f.material_override = fm; n.add_child(f); return n
func _ground(p: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.5, 0), p - Vector3(0, 3, 0), 1); var h := m.space.intersect_ray(q); return h.position if not h.is_empty() else p
func col(o: int) -> Color: return Color(0.82, 0.82, 0.80) if o < 0 else (UI.FRIEND if m.me and o == m.me.team else UI.FOE)
func _process(dt: float) -> void:
	t += dt; if m == null or m.mode == null: return
	var pub := m.mode.pub
	for f in pub.get("flags", []):
		if not rings.has(f[0]): var g := _ground(f[1]); var w := _wall(Vector2(f[5], 0), false); add_child(w); w.global_position = g; rings[f[0]] = w; var fl := _flag(); add_child(fl); fl.global_position = g; fl.rotation.y = 0.7; flags[f[0]] = fl
		var c := col(f[2]); (rings[f[0]].material_override as ShaderMaterial).set_shader_parameter("col", c); (rings[f[0]].material_override as ShaderMaterial).set_shader_parameter("busy", 1.0 if f[4] else 0.0); var cl: MeshInstance3D = flags[f[0]].get_node("cloth"); cl.material_override.set_shader_parameter("col", c); cl.position.y = lerpf(1.15, 3.08, absf(f[3])) if f[2] < 0 else lerpf(cl.position.y, 1.15 + 1.93 * absf(f[3]), 0.1)
	if pub.has("hill"):
		var h: Array = pub.hill; var k := "h%s" % h[0]
		if not rings.has(k):
			for o in rings.values(): o.queue_free()
			rings.clear(); var w := _wall(h[4], true); add_child(w); w.global_position = _ground(h[0]); rings[k] = w
		var mt: ShaderMaterial = rings[k].material_override; mt.set_shader_parameter("col", UI.GOLD if h[2] else col(h[1])); mt.set_shader_parameter("busy", 1.0 if h[2] else 0.0)
	for s in pub.get("sites", []):
		if not rings.has(s[0]): var w := _wall(Vector2(s[2], 0), false); add_child(w); w.global_position = _ground(s[1]); rings[s[0]] = w
		(rings[s[0]].material_override as ShaderMaterial).set_shader_parameter("col", UI.FOE if m.me and pub.get("attack", 0) == m.me.team else UI.FRIEND)
	if pub.has("bomb"):
		var b: Dictionary = pub.bomb; var at := Vector3.INF
		if b.size(): at = b.p
		elif pub.get("drop", Vector3.INF) != Vector3.INF: at = pub.drop
		if at == Vector3.INF:
			if bomb: bomb.queue_free(); bomb = null
		else:
			if bomb == null:
				bomb = GunModel.scene("charge").instantiate(); add_child(bomb); blink = MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(0.7, 0.7); q.orientation = PlaneMesh.FACE_Y; blink.mesh = q; blink.position.y = 0.16; var bm := ShaderMaterial.new(); bm.shader = load("res://fx/ring.gdshader"); bm.set_shader_parameter("col", UI.FOE); blink.material_override = bm; bomb.add_child(blink)
			bomb.global_position = at + Vector3(0, 0.05, 0); if b.size():
				beep -= dt
				if beep <= 0.0: beep = clampf(float(pub.get("clock", 20.0)) / 40.0, 0.09, 1.0); Sfx.at("ui/beep", at, 4.0, 1.0, 60.0); blink.visible = true
				elif beep < 0.75 * clampf(float(pub.get("clock", 20.0)) / 40.0, 0.09, 1.0): blink.visible = false
