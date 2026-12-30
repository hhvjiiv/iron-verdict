class_name GameMap
extends Node3D
## A built level: publishes its baked lighting to the shaders and exposes gameplay metadata.
@export var info: Dictionary
@export var vols: Array
@export var pano: Texture2DArray
@export var sky_tex: Texture2D
var env: WorldEnvironment
var _pano_pos: Array[Vector3] = []
var _pa := 0
var _pb := 0
var _pt := 1.0
var _grade: Array = [1.0, 1.0, 0.0, 0.0]
var _vol_l: Array[Image]
var _vol_g: Array[Image]
var _vol_s: Array[Image]
var exposure := 1.0

func _ready() -> void:
	apply_lighting()

func v3(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])

func apply_lighting() -> void:
	var g := RenderingServer
	var set_g := func(k: String, v: Variant) -> void: g.global_shader_parameter_set(k, v)
	set_g.call("iv_sun_dir", v3(info.sun_dir)); set_g.call("iv_sun_col", v3(info.sun_col))
	var e: Dictionary = info.env; set_g.call("iv_fog", Vector4(e.fog[0], e.fog[1], e.fog[2], e.fog[3])); set_g.call("iv_fog2", Vector4(e.fog2[0], e.fog2[1], e.fog2[2], e.fog2[3]))
	var p: Dictionary = info.probe; var st := v3(p.step); var dm := v3(p.dim); set_g.call("iv_vol_org", v3(p.org) - st * 0.5); set_g.call("iv_vol_inv", Vector3.ONE / (st * dm))
	var i := 0
	for k in ["iv_vol_r", "iv_vol_g", "iv_vol_b", "iv_vol_s"]: set_g.call(k, vols[i]); i += 1
	set_g.call("iv_pano", pano); set_g.call("iv_pano_i", Vector4(0, 0, 0, 1))
	for a in info.meta.pano: _pano_pos.append(v3(a))
	env = WorldEnvironment.new(); var en := Environment.new(); var sk := Sky.new(); var sm := ShaderMaterial.new(); sm.shader = load("res://world/shaders/sky.gdshader")
	sm.set_shader_parameter("tex", sky_tex); sm.set_shader_parameter("vmax", info.sky_v); sm.set_shader_parameter("sun_dir", v3(info.sun_dir)); sm.set_shader_parameter("sun_col", v3(info.sun_col)); var hz: Array = e.get("haze", [.7, .7, .7, 0]); sm.set_shader_parameter("haze", Color(hz[0], hz[1], hz[2], hz[3]))
	sk.sky_material = sm; sk.radiance_size = Sky.RADIANCE_SIZE_32; sk.process_mode = Sky.PROCESS_MODE_QUALITY
	en.background_mode = Environment.BG_SKY; en.sky = sk; en.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; en.ambient_light_color = Color.BLACK; en.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	en.tonemap_mode = Environment.TONE_MAPPER_LINEAR; _grade = e.get("grade", [1.0, 1.04, 0.12, 0.0]); var tn: Array = e.get("tint", [1, 1, 1]); set_g.call("iv_tint", v3(tn)); var sh: Array = e.get("shade", [1, 1, 1, 0]); set_g.call("iv_shade_tint", Vector4(sh[0], sh[1], sh[2], sh[3]))
	_vol_l = (vols[0] as Texture3D).get_data(); _vol_g = (vols[1] as Texture3D).get_data(); _vol_s = (vols[3] as Texture3D).get_data()
	env.environment = en; add_child(env)

## ahead: from the eye to what it looks at. metering part of that keeps a sunlit yard readable from inside a dark booth
func update_view(pos: Vector3, dt: float, ahead := Vector3.ZERO) -> void:
	## crossfade the reflection panorama nearest to the camera
	if _pano_pos.is_empty(): return
	var best := 0; var bd := INF
	for i in _pano_pos.size():
		var d := _pano_pos[i].distance_squared_to(pos)
		if d < bd: bd = d; best = i
	if best != _pb and _pt >= 1.0: _pa = _pb; _pb = best; _pt = 0.0
	var l := luminance_at(pos); if ahead != Vector3.ZERO: l = exp(0.46 * log(l + 0.01) + 0.27 * log(luminance_at(pos + ahead * 0.45) + 0.01) + 0.27 * log(luminance_at(pos + ahead * 0.88) + 0.01))
	var want := clampf(0.78 / pow(l + 0.10, 0.56), 0.52, 2.6)
	exposure = want if dt > 5.0 else lerpf(exposure, want, 1.0 - exp(-dt * (2.6 if want < exposure else 1.5)))
	RenderingServer.global_shader_parameter_set("iv_grade", Vector4(exposure * float(_grade[0]), _grade[1], _grade[2], lerpf(1.0, 0.80, smoothstep(1.05, 2.3, exposure))))
	_pt = minf(1.0, _pt + dt * 2.5); RenderingServer.global_shader_parameter_set("iv_pano_i", Vector4(_pa, _pb, _pt, 1.0))

func luminance_at(pos: Vector3) -> float:
	## ambient plus sun energy around a point, drives eye adaptation
	var p: Dictionary = info.probe; var q := (pos - v3(p.org)) / v3(p.step); var x := clampi(roundi(q.x), 0, int(p.dim[0]) - 1); var y := clampi(roundi(q.y), 0, int(p.dim[1]) - 1); var z := clampi(roundi(q.z), 0, int(p.dim[2]) - 1)
	return _vol_l[z].get_pixel(x, y).r * 0.45 + _vol_g[z].get_pixel(x, y).r * 0.55 + _vol_s[z].get_pixel(x, y).r * 0.55

func sun_at(pos: Vector3) -> float:
	var p: Dictionary = info.probe; var q := (pos - v3(p.org)) / v3(p.step)
	return _vol_s[clampi(roundi(q.z), 0, int(p.dim[2]) - 1)].get_pixel(clampi(roundi(q.x), 0, int(p.dim[0]) - 1), clampi(roundi(q.y), 0, int(p.dim[1]) - 1)).r

func glow(on: bool) -> void:
	var e := env.environment; e.glow_enabled = on; if not on: return
	e.glow_intensity = 0.55; e.glow_strength = 0.9; e.glow_bloom = 0.0; e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN; e.glow_hdr_threshold = 0.92; e.glow_hdr_scale = 1.6
	for i in 7: e.set_glow_level(i, [0.0, 0.6, 0.9, 0.7, 0.35, 0.0, 0.0][i])
