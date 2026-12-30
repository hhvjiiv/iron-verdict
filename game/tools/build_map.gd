extends SceneTree
## Assembles res://maps/<name>/<name>.scn from the binary written by tools/mapbuild.py
const DIR := "res://maps/%s/"
func _init() -> void:
	for n in OS.get_cmdline_user_args(): build(n)
	quit()
static func read_dict(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ); var d := {}
	for _i in f.get_32():
		var k := f.get_buffer(f.get_32()).get_string_from_utf8(); var t := f.get_8(); var dims := []
		for _j in f.get_32(): dims.append(f.get_32())
		var c := 1
		for x in dims: c *= x
		d[k] = {"t": t, "d": dims, "b": f.get_buffer(c * 4)}
	return d
func half_image(b: PackedByteArray, w: int, h: int, comps: int, stride: int, off: PackedInt32Array, z: int, scale := 1.0) -> PackedByteArray:
	var o := PackedByteArray(); o.resize(w * h * comps * 2); var p := 0
	for i in w * h:
		for c in off: o.encode_half(p, b.decode_float(((z * w * h + i) * stride + c) * 4) * scale); p += 2
	return o
## The author tool cuts a map into 18 m cells per material, many hold a handful of triangles. A draw costs a phone more than a thousand
## triangles do, so neighbours are joined until a piece is worth culling on its own.
static func join(list: Array, limit: int, reach: float) -> Array:
	var sum := 0; var lo := Vector3.INF; var hi := -Vector3.INF; for s in list: sum += int(s.tris); lo = lo.min(s.lo); hi = hi.max(s.hi)
	var e := hi - lo; if list.size() == 1 or (sum <= limit and maxf(e.x, e.z) <= reach): return [list]
	var ax := 0 if e.x >= e.z else 2; list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.lo[ax] + a.hi[ax] < b.lo[ax] + b.hi[ax])
	var k := 0; var half := 0; while k < list.size() - 1 and (k == 0 or half + int(list[k].tris) * 0.5 < sum * 0.5): half += int(list[k].tris); k += 1
	return join(list.slice(0, k), limit, reach) + join(list.slice(k), limit, reach)
const PIECE := {"vb": [8000, 60.0], "prop": [8000, 60.0], "gnd": [5000, 60.0], "lm": [5000, 200.0], "leaf": [4000, 400.0], "emis": [4000, 400.0]}
static func joined(M: Dictionary, D: Dictionary) -> Array: # [surface, [keys of the cells that make it up]]
	var by := {}; var out := []; var i := 0
	for s in M.surfaces:
		var k := "s%d_" % i; i += 1; if s.detail or not PIECE.has(s.kind) or M.meta.get("big", false): out.append([s, [k]]); continue
		var lo := Vector3.INF; var hi := -Vector3.INF; for v in D[k + "v"].b.to_vector3_array(): lo = lo.min(v); hi = hi.max(v)
		if not by.has(s.kind): by[s.kind] = []
		by[s.kind].append({"s": s, "k": k, "lo": lo, "hi": hi, "tris": s.tris})
	for kind in by:
		for g in join(by[kind], PIECE[kind][0], PIECE[kind][1]):
			var q: Dictionary = g[0].s.duplicate(); q.tris = 0
			for x in g: q.tris += int(x.s.tris)
			out.append([q, g.map(func(x: Dictionary) -> String: return x.k)])
	return out
static func stack(D: Dictionary, ks: Array, part: String) -> PackedByteArray:
	var b := PackedByteArray()
	for k in ks: b.append_array(D[k + part].b)
	return b
static func stack_index(D: Dictionary, ks: Array, part := "i") -> PackedInt32Array:
	if ks.size() == 1: return D[ks[0] + part].b.to_int32_array()
	var o := PackedInt32Array(); var base := 0
	for k in ks:
		for j in D[k + part].b.to_int32_array(): o.append(j + base)
		base += D[k + "v"].b.size() / 12
	return o
func build(n: String) -> void:
	var dir := DIR % n; var M: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "map.json")); var D := read_dict(dir + "map.bin")
	var root := Node3D.new(); root.name = n.capitalize().replace(" ", ""); root.set_script(load("res://world/game_map.gd"))
	var T := func(p: String) -> Resource: return load(dir + p) if ResourceLoader.exists(dir + p) else null
	var mats := {}; var noise := load("res://world/tex/noise.png")
	var mk := func(sh: String, pr: Dictionary, prio := 0) -> ShaderMaterial:
		var m := ShaderMaterial.new(); m.shader = load("res://world/shaders/%s.gdshader" % sh); m.render_priority = prio
		for k in pr: m.set_shader_parameter(k, pr[k])
		return m
	var dt: Resource = load("res://world/tex/surf.png"); var ld := PackedVector4Array(); var lh := PackedFloat32Array(); ld.resize(32); lh.resize(32); var li := 0
	for l in M.layers: var f: Array = l.get("fine", [-1, 1, 0, 0]); ld[li] = Vector4(f[0], f[1], f[2], f[3]); lh[li] = float(l.get("deep", 0.0)) / float(l.tile); li += 1
	var la: Resource = T.call("lm_a.png"); var lb: Resource = T.call("lm_b.png"); var ma: Resource = T.call("mat_a.png"); var mn: Resource = T.call("mat_n.png")
	mats["lm"] = mk.call("world_lm", {"tex_a": ma, "tex_n": mn, "lm_a": la, "lm_b": lb, "noise": noise, "tex_d": dt, "lay_d": ld, "lay_h": lh}); mats["gnd"] = mk.call("world_gnd", {"tex_a": ma, "tex_n": mn, "lm_a": la, "lm_b": lb, "noise": noise, "tex_d": dt, "lay_d": ld, "lay_h": lh})
	mats["vb"] = mk.call("world_vb", {"tex_a": ma, "tex_n": mn, "noise": noise, "tex_d": dt, "lay_d": ld, "lay_h": lh}); var no := PackedVector4Array(); no.resize(32); no.fill(Vector4(-1, 1, 0, 0)); mats["prop"] = mk.call("world_vb", {"tex_a": T.call("prop_a.png"), "tex_n": T.call("prop_n.png"), "noise": noise, "tex_d": dt, "lay_d": no})
	mats["leaf"] = mk.call("leaf", {"tex_a": load("res://world/tex/cutouts.png")}); mats["emis"] = mk.call("emis", {}); mats["glass"] = mk.call("glass", {"noise": noise}, 2); mats["decal"] = mk.call("decal", {"tex_a": load("res://world/tex/decals.png"), "lm_a": la, "lm_b": lb}, 1)
	var world := Node3D.new(); world.name = "Static"; root.add_child(world); var i := 0; var tot := 0
	for sk in joined(M, D):
		var s: Dictionary = sk[0]; var ks: Array = sk[1]; var a := []; a.resize(Mesh.ARRAY_MAX); i += 1; var has := func(part: String) -> bool: return D.has(ks[0] + part)
		a[Mesh.ARRAY_VERTEX] = stack(D, ks, "v").to_vector3_array(); a[Mesh.ARRAY_NORMAL] = stack(D, ks, "n").to_vector3_array(); a[Mesh.ARRAY_TANGENT] = stack(D, ks, "t").to_float32_array(); a[Mesh.ARRAY_TEX_UV] = stack(D, ks, "uv").to_vector2_array(); a[Mesh.ARRAY_COLOR] = stack(D, ks, "c").to_color_array(); a[Mesh.ARRAY_INDEX] = stack_index(D, ks)
		if has.call("uv2"): a[Mesh.ARRAY_TEX_UV2] = stack(D, ks, "uv2").to_vector2_array()
		if has.call("c0"): a[Mesh.ARRAY_CUSTOM0] = stack(D, ks, "c0")
		if has.call("c1"): a[Mesh.ARRAY_CUSTOM1] = stack(D, ks, "c1")
		if has.call("c2"): a[Mesh.ARRAY_CUSTOM2] = stack(D, ks, "c2")
		var im := ImporterMesh.new(); var fl := Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, mats[s.kind], s.name, fl)
		if s.kind in ["vb", "prop"] and s.tris > 200: im.generate_lods(30.0, 60.0, [])
		var mi := MeshInstance3D.new(); mi.name = s.name; mi.mesh = im.get_mesh(); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; tot += s.tris
		if M.meta.get("big", false) and s.name != "decals" and not s.name.ends_with("_0"): # far culling for the large map
			mi.visibility_range_end = {"gnd": 0.0, "lm": 330.0, "vb": 190.0, "prop": 170.0, "leaf": 300.0, "emis": 120.0, "glass": 120.0}.get(s.kind, 200.0); mi.visibility_range_end_margin = 12.0
		if s.detail: mi.visibility_range_end = 26.0; mi.visibility_range_end_margin = 2.0; mi.add_to_group("detail", true)
		world.add_child(mi)
	# shadow proxy lives on its own layer, only the shadow camera sees it
	var px := Node3D.new(); px.name = "ShadowProxy"; root.add_child(px); var ci := 0
	var casters := []
	while D.has("shadow_%d_v" % ci):
		var k := "shadow_%d_" % ci; ci += 1; var lo := Vector3.INF; var hi := -Vector3.INF; for v in D[k + "v"].b.to_vector3_array(): lo = lo.min(v); hi = hi.max(v)
		casters.append({"k": k, "lo": lo, "hi": hi, "tris": D[k + "i"].b.size() / 12})
	ci = 0
	if casters.size():
		for g in join(casters, 2600, 400.0 if not M.meta.get("big", false) else 1.0):
			var ks: Array = g.map(func(x: Dictionary) -> String: return x.k); var sa := []; sa.resize(Mesh.ARRAY_MAX); sa[Mesh.ARRAY_VERTEX] = stack(D, ks, "v").to_vector3_array(); sa[Mesh.ARRAY_INDEX] = stack_index(D, ks); var sm := ArrayMesh.new(); sm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sa)
			var smi := MeshInstance3D.new(); smi.name = "c%d" % ci; smi.mesh = sm; smi.layers = 1 << 10; smi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; smi.material_override = load("res://world/shaders/shadow_static.tres"); px.add_child(smi); ci += 1
	var body := Node3D.new(); body.name = "Collision"; root.add_child(body); var nav_faces := PackedVector3Array()
	for sf in M.collision:
		var f: PackedVector3Array = D["col_" + sf].b.to_vector3_array(); var sb := StaticBody3D.new(); sb.name = sf; sb.set_meta("surf", sf); sb.collision_layer = {"glass": 2, "fence": 4, "none": 8}.get(sf, 1); sb.collision_mask = 0; var cs := CollisionShape3D.new(); cs.name = "s"; var sh := ConcavePolygonShape3D.new(); sh.backface_collision = sf in ["glass", "fence", "none"]; sh.set_faces(f); cs.shape = sh; sb.add_child(cs); body.add_child(sb); if sf != "glass": nav_faces.append_array(f)
	var NV: Dictionary = M.meta.get("nav", {"cell": 0.2, "height": 0.1, "radius": 0.4, "climb": 0.4}); var nm := NavigationMesh.new(); nm.cell_size = NV.cell; nm.cell_height = NV.height; nm.agent_radius = NV.radius; nm.agent_height = 1.6; nm.agent_max_climb = NV.climb; nm.agent_max_slope = 48.0; nm.region_min_size = 6.0; nm.edge_max_error = 1.2; nm.filter_ledge_spans = false
	var B: Array = M.bounds; nm.filter_baking_aabb = AABB(Vector3(B[0][0], minf(-2.0, B[0][1]), B[0][2]), Vector3(B[1][0] - B[0][0], maxf(30.0, B[1][1] - B[0][1]), B[1][2] - B[0][2]))
	var src := NavigationMeshSourceGeometryData3D.new(); src.add_faces(nav_faces, Transform3D.IDENTITY); NavigationServer3D.bake_from_source_geometry_data(nm, src); var nr := NavigationRegion3D.new(); nr.name = "Nav"; nr.navigation_mesh = nm; root.add_child(nr)
	# probes
	var P: Dictionary = M.probe; var dx := int(P.dim[0]); var dy := int(P.dim[1]); var dz := int(P.dim[2]); var vols := []
	for ch in 3:
		var im3: Array[Image] = []
		for z in dz: im3.append(Image.create_from_data(dx, dy, false, Image.FORMAT_RGBAH, half_image(D.probe_sh.b, dx, dy, 4, 12, PackedInt32Array([ch * 4, ch * 4 + 1, ch * 4 + 2, ch * 4 + 3]), z)))
		var t3 := ImageTexture3D.new(); t3.create(Image.FORMAT_RGBAH, dx, dy, dz, false, im3); vols.append(t3)
	var ims: Array[Image] = []
	for z in dz: ims.append(Image.create_from_data(dx, dy, false, Image.FORMAT_RH, half_image(D.probe_sun.b, dx, dy, 1, 1, PackedInt32Array([0]), z)))
	var ts := ImageTexture3D.new(); ts.create(Image.FORMAT_RH, dx, dy, dz, false, ims); vols.append(ts)
	var pims: Array[Image] = []; var np := int(D["pano0"].d[0])
	for p in np:
		var w := int(D["pano0"].d[2]); var h := int(D["pano0"].d[1]); var W := w; var H := h; var data := PackedByteArray(); var lv := 0
		while true:
			var key := "pano%d" % lv
			if D.has(key): data.append_array(_rgb_half(D[key].b, w * h, p))
			else: data.append_array(data.slice(data.size() - 8, data.size()))
			if w == 1 and h == 1: break
			w = maxi(1, w / 2); h = maxi(1, h / 2); lv += 1
		pims.append(Image.create_from_data(W, H, true, Image.FORMAT_RGBAH, data))
	var pa := Texture2DArray.new(); pa.create_from_images(pims)
	root.set("info", M); root.set("vols", vols); root.set("pano", pa); root.set("sky_tex", T.call("sky.jpg"))
	_own(root, root); var ps := PackedScene.new(); ps.pack(root); var e := ResourceSaver.save(ps, dir + n + ".scn", ResourceSaver.FLAG_COMPRESS)
	print("[build_map] %s surfaces=%d tris=%d nav_polys=%d save=%d size=%.1fMB" % [n, i, tot, nm.get_polygon_count(), e, FileAccess.get_file_as_bytes(dir + n + ".scn").size() / 1e6]); root.free()
func _rgb_half(b: PackedByteArray, n: int, p: int) -> PackedByteArray:
	var o := PackedByteArray(); o.resize(n * 8); var one := PackedByteArray(); one.resize(2); one.encode_half(0, 1.0); var ov := one.decode_u16(0)
	for i in n:
		var q := (p * n + i) * 12
		o.encode_half(i * 8, minf(b.decode_float(q), 60.0)); o.encode_half(i * 8 + 2, minf(b.decode_float(q + 4), 60.0)); o.encode_half(i * 8 + 4, minf(b.decode_float(q + 8), 60.0)); o.encode_u16(i * 8 + 6, ov)
	return o
func _own(n: Node, r: Node) -> void:
	for c in n.get_children(): c.owner = r; _own(c, r)
