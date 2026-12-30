extends Node
## Persistent options and device profile.
const DEF := {"gfx": 1, "fps": 60, "scale": 1.0, "fov": 58.0, "sens": 1.0, "sens_ads": 0.72, "sens_scope": 0.45, "accel": true, "invert": false, "gyro": 0, "gyro_sens": 1.0, "assist": 0.7, "assist_on": true, "autofire": false, "ads_hold": false, "sprint_auto": true, "crouch_toggle": true, "vol_master": 0.9, "vol_sfx": 1.0, "vol_music": 0.55, "vol_voice": 0.9, "vol_ui": 0.8, "blood": true, "haptics": true, "hud_alpha": 0.85, "radar_rot": true, "shake": 1.0, "names": true, "dmg_nums": true, "layout": {}, "pad_sens": 1.0, "adaptive": true, "server": "", "colorblind": 0, "ptt": true, "voice": true, "fps_show": false, "hit_vol": 0.8, "tutorial": false, "pace": {}}
var v := {}
signal changed(key: String)
var web := OS.has_feature("web")
var mobile := OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios")
var touch := false
func _ready() -> void:
	v = DEF.duplicate(true); if FileAccess.file_exists("user://settings.json"):
		var d: Variant = JSON.parse_string(FileAccess.get_file_as_string("user://settings.json"))
		if d is Dictionary: for k in d: if DEF.has(k) and typeof(DEF[k]) in [typeof(d[k]), TYPE_INT, TYPE_FLOAT]: v[k] = int(d[k]) if DEF[k] is int and not DEF[k] is bool else d[k]
	else: _autodetect()
	touch = mobile or DisplayServer.is_touchscreen_available(); for a in OS.get_cmdline_user_args():
		if a == "touch": touch = true
		elif a.begins_with("gfx="): v.gfx = clampi(int(a.substr(4)), 0, 3)
	apply()
func _autodetect() -> void:
	var n := OS.get_processor_count(); var mem: float = float(OS.get_memory_info().get("physical", 0)) / 1073741824.0
	if web: v.gfx = _browser_level()
	elif mobile: v.gfx = 2 if n >= 8 and mem > 7.0 else (1 if n >= 6 else 0)
	else: v.gfx = 3
	var hz := DisplayServer.screen_get_refresh_rate(); if hz >= 88.0 and v.gfx >= 2: v.fps = 90 if hz < 119.0 else 120
## the engine never sees more than two cores in a browser, so ask the page. a guess that is too high corrects itself in the first match
func _browser_level() -> int:
	var gpu := str(JavaScriptBridge.eval("window.IV_GPU || ''")).to_lower(); var cores := int(JavaScriptBridge.eval("navigator.hardwareConcurrency || 2"))
	for k in ["swiftshader", "llvmpipe", "software", "basic render"]: if k in gpu: return 0
	if not mobile: return 2 if cores >= 8 or "apple" in gpu else 1
	if "apple" in gpu: return 2
	for k in ["adreno (tm) 7", "adreno (tm) 8", "adreno (tm) 66", "adreno (tm) 65", "adreno (tm) 69", "xclipse", "immortalis", "mali-g71", "mali-g72", "mali-g77", "mali-g78"]: if k in gpu: return 1
	return 0
## laptops with a touch screen, tablets with a keyboard: the last device used decides which controls are shown
func _input(e: InputEvent) -> void:
	if e is InputEventScreenTouch and e.pressed and not touch: touch = true; changed.emit("touch")
	elif touch and not mobile and e.device != InputEvent.DEVICE_ID_EMULATION and (e is InputEventKey and e.pressed or e is InputEventMouseButton and e.pressed) and not OS.get_cmdline_user_args().has("touch"): touch = false; changed.emit("touch")
func get_v(k: String) -> Variant: return v.get(k, DEF.get(k))
func set_v(k: String, x: Variant) -> void: v[k] = x; apply(k); save(); changed.emit(k)
func gfx() -> int: return int(v.gfx)
func res() -> float: return float(v.scale) * [0.70, 0.85, 1.0, 1.0][gfx()] ## resolution of the 3D picture before the smoothness control
## the address typed by the player, otherwise the one the build shipped with (release.py --server)
func server() -> String:
	var s := String(v.server).strip_edges(); if s != "": return s
	for a in OS.get_cmdline_user_args(): if a.begins_with("service="): return a.substr(8) # the page came from its own service
	return String(ProjectSettings.get_setting("application/config/service_url", ""))
func save() -> void: var f := FileAccess.open("user://settings.json", FileAccess.WRITE); if f: f.store_string(JSON.stringify(v))
func apply(k := "") -> void:
	if k in ["", "fps"]: Engine.max_fps = int(v.fps) if not web else 0
	if k.begins_with("vol") or k == "":
		for b in {"Master": "vol_master", "SFX": "vol_sfx", "Music": "vol_music", "Voice": "vol_voice", "UI": "vol_ui"}: var i := AudioServer.get_bus_index(b); if i >= 0: AudioServer.set_bus_volume_db(i, linear_to_db(maxf(0.0001, float(v[{"Master": "vol_master", "SFX": "vol_sfx", "Music": "vol_music", "Voice": "vol_voice", "UI": "vol_ui"}[b]]))))
	if k in ["", "gfx", "scale"]:
		var vp := get_viewport(); if vp == null: return
		vp.scaling_3d_scale = res(); vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][gfx()] as Viewport.MSAA; vp.mesh_lod_threshold = [3.0, 2.0, 1.2, 1.0][gfx()]
		RenderingServer.global_shader_parameter_set("iv_q", Vector4(float(gfx() >= 1), float(gfx() >= 3), 0, 0)) # surface grain, shifting relief
## sun shadow: [mode, resolution, span, update every n frames]
func shadow() -> Array: return [[0, 0, 0.0, 1], [1, 1024, 44.0, 1], [2, 2048, 46.0, 1], [2, 2048, 58.0, 1]][gfx()]
func glow() -> bool: return gfx() >= 2
func buzz(ms: int, amp := 0.5) -> void: if v.haptics and mobile: Input.vibrate_handheld(ms, amp)
