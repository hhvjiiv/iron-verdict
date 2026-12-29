class_name GunModel
extends Node3D
## An assembled weapon: base model, attachments, camo and animated parts. Used in the hands, on soldiers, in menus and as pickups.
static var _scn := {}
var id := ""
var sock := {}
var parts := {}
var base := {}
var mats: Array[ShaderMaterial] = []
var optic: Node3D
var aim := Vector3(0, 0.05, 0.1)
var muzzle := Vector3(0, 0, -0.45)
var lens: MeshInstance3D
var low := false
var peep := false; var lens_r := 0.0
var laser := Vector3.INF      # emitter position in weapon space when a laser is fitted
var mag_scale := 1.0

static func scene(n: String) -> PackedScene:
	if not _scn.has(n): _scn[n] = load("res://weapons/models/%s.scn" % n)
	return _scn[n]
static func v(a: Variant) -> Vector3: return Vector3(a[0], a[1], a[2])

## vm: first person version with moving parts. world: the merged low cost version carried by soldiers
func build(wid: String, att := {}, camo := "", vm := false, world := false) -> GunModel:
	id = wid; for c in get_children(): c.queue_free()
	parts.clear(); mats.clear(); optic = null; lens = null; laser = Vector3.INF; peep = false
	low = world; var m: Node3D = _piece(wid); add_child(m); sock = (m.get_meta("sock") as Dictionary).duplicate(true); _adopt(m, camo, vm)
	for c in m.get_children(): parts[c.name] = c; base[c.name] = (c as Node3D).transform
	aim = v(sock.get("aim", [0, .05, .1])); muzzle = v(sock.get("muzzle", [0, 0, -.45])); var o: String = att.get("optic", DB.W.get(wid, {}).get("optic", ""))
	if o != "" and o != "none" and sock.has("rail"):
		optic = _piece(o); add_child(optic); optic.position = v(sock.rail); _adopt(optic, "", vm); var os: Dictionary = optic.get_meta("sock"); aim = v(sock.rail) + v(os.get("aim", [0, .03, 0]))
		if parts.has("irons") and not wid in ["volk", "strelok"]: parts.irons.visible = false
		if parts.has("irons") and o in ["o_acog", "o_scope", "o_marksman"]: parts.irons.visible = false
		var inf: Dictionary = optic.get_meta("info")
		if vm and inf.get("kind", "") in ["dot", "holo", "prism"]:
			lens = MeshInstance3D.new(); var q := QuadMesh.new(); var L: Array = inf.lens; if inf.kind == "prism": L = [0.0835, L[1], L[2], 0.0168]
			var r: float = L[3]; lens_r = r; peep = inf.kind == "prism"; q.size = Vector2(r, r) * 2.0; lens.mesh = q; var lm := ShaderMaterial.new(); lm.shader = load("res://weapons/reticle.gdshader"); lm.set_shader_parameter("kind", {"dot": 0, "holo": 1, "prism": 2}[inf.kind]); lm.render_priority = 5; lens.material_override = lm; optic.add_child(lens); lens.position = Vector3(L[2], L[1], -float(L[0]) * (-1.0 if inf.kind == "prism" else 1.0)); lens.visible = not peep
	var mz: String = att.get("muzzle", "")
	if mz != "" and mz != "none": var a: Node3D = _piece(mz); add_child(a); a.position = muzzle + Vector3(0, 0, 0.004); _adopt(a, camo, vm); muzzle += v(a.get_meta("sock").get("muzzle", [0, 0, -.06]))
	var un: String = att.get("under", "")
	if un != "" and un != "none" and sock.has("under"): var a: Node3D = _piece(un); add_child(a); a.position = v(sock.under); _adopt(a, camo, vm); sock["hand"] = [0, sock.under[1] - (0.055 if un == "g_vert" else 0.030), sock.under[2]]; sock["vert"] = un == "g_vert"
	if att.get("side", "none") == "l_laser" and sock.has("side"): var a: Node3D = _piece("l_laser"); add_child(a); a.position = v(sock.side) + Vector3(0.008, 0, 0); laser = a.position + Vector3(0.006, 0, -0.042); _adopt(a, "", vm)
	mag_scale = 1.22 if att.get("mag", "") == "mag_ext" else 1.0
	if parts.has("mag") and mag_scale != 1.0:
		var mc := v(sock.get("magc", [0, -.1, 0])); var top := minf(mc.y + 0.06, -0.02); parts.mag.transform = Transform3D(Basis.from_scale(Vector3(1, mag_scale, 1)), Vector3(0, top - top * mag_scale, 0)); base["mag"] = parts.mag.transform
	return self

func _piece(n: String) -> Node3D:
	var s := scene(n).instantiate() as Node3D; if not low or not s.has_meta("world"): return s
	var o := Node3D.new(); o.name = n; o.set_meta("sock", s.get_meta("sock")); o.set_meta("info", s.get_meta("info")); var b := MeshInstance3D.new(); b.name = "body"; b.mesh = s.get_meta("world"); b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.add_child(b)
	var ir := s.get_node_or_null("irons") as MeshInstance3D; if ir: var c := MeshInstance3D.new(); c.name = "irons"; c.mesh = ir.mesh; c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; c.visibility_range_end = 16.0; o.add_child(c)
	s.free(); return o
func _adopt(n: Node3D, camo: String, vm: bool) -> void:
	var made := {}
	for c in n.get_children():
		if not c is MeshInstance3D: continue
		var src: ShaderMaterial = c.mesh.surface_get_material(0)
		if not made.has(src): var m: ShaderMaterial = src.duplicate(); m.set_shader_parameter("camo", WeaponSkin.camo_index(camo)); m.set_shader_parameter("vm", 1.0 if vm else 0.0); m.set_shader_parameter("glow", 1.4 if camo == "magma" else 0.0); m.set_shader_parameter("camo_scale", 5.0 if camo in ["carbon", "digital", "diamond"] else 3.4); made[src] = m; mats.append(m)
		c.set_surface_override_material(0, made[src]); c.layers = 1 if not vm else 2
		if vm: c.extra_cull_margin = 4.0; c.lod_bias = [0.2, 0.6, 8.0, 8.0][Settings.gfx()]

func reset_parts() -> void:
	for k in parts: parts[k].transform = base[k]; parts[k].visible = true if k != "irons" else parts[k].visible

## travel 0..1 of the reciprocating parts, turn 0..1 for a bolt handle
func set_bolt(x: float, turn := 0.0, pump := false) -> void:
	var tr := {"longbow": .085, "huntsman": .085}.get(id, .055) as float
	if parts.has("bolt") and not pump: parts.bolt.transform = base.bolt * Transform3D(Basis(Vector3(0, 0, 1), -turn * 1.05), Vector3(0, 0, x * tr))
	elif parts.has("bolt"): parts.bolt.position = base.bolt.origin + Vector3(0, 0, x * .06)
	if parts.has("slide"): parts.slide.position = base.slide.origin + Vector3(0, 0, x * .040)
	if parts.has("charge") and pump: parts.charge.position = base.charge.origin + Vector3(0, 0, x * .085)
