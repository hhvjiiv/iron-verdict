extends Node
## Pooled audio. Positional voices pan and attenuate; gun tails change between open air and interiors.
var cache := {}; var p3: Array[AudioStreamPlayer3D] = []; var p2: Array[AudioStreamPlayer] = []; var i3 := 0; var i2 := 0; var music: AudioStreamPlayer; var amb: AudioStreamPlayer; var amb2: AudioStreamPlayer; var vo: AudioStreamPlayer; var vo_q: Array = []; var indoor := 0.0; var last := {}; var duck := 0.0; var muffled := 0.0; var sq_t := 0.0
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for b in ["SFX", "Music", "Voice", "UI", "Ambience"]: if AudioServer.get_bus_index(b) < 0: AudioServer.add_bus(); AudioServer.set_bus_name(AudioServer.bus_count - 1, b); AudioServer.set_bus_send(AudioServer.bus_count - 1, "SFX" if b == "Ambience" else "Master")
	var si := AudioServer.get_bus_index("SFX"); if AudioServer.get_bus_effect_count(si) == 0: var lp := AudioEffectLowPassFilter.new(); lp.cutoff_hz = 20500; AudioServer.add_bus_effect(si, lp); AudioServer.set_bus_effect_enabled(si, 0, false); var lim := AudioEffectHardLimiter.new(); lim.ceiling_db = -0.6; lim.pre_gain_db = 1.0; AudioServer.add_bus_effect(AudioServer.get_bus_index("Master"), lim)
	for i in 26: var a := AudioStreamPlayer3D.new(); a.bus = "SFX"; a.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; a.panning_strength = 1.6; a.attenuation_filter_cutoff_hz = 3200; a.attenuation_filter_db = -20; add_child(a); p3.append(a)
	for i in 12: var a := AudioStreamPlayer.new(); a.bus = "UI"; add_child(a); p2.append(a)
	music = AudioStreamPlayer.new(); music.bus = "Music"; add_child(music); amb = AudioStreamPlayer.new(); amb.bus = "Ambience"; add_child(amb); amb2 = AudioStreamPlayer.new(); amb2.bus = "Ambience"; add_child(amb2); vo = AudioStreamPlayer.new(); vo.bus = "Voice"; add_child(vo); vo.finished.connect(_vo_next); Settings.apply("vol")
func st(n: String) -> AudioStream:
	if not cache.has(n): var p := "res://audio/" + n + ".ogg"; cache[n] = load(p) if ResourceLoader.exists(p) else null
	return cache[n]
func ui(n: String, db := 0.0, pitch := 1.0) -> void:
	var s := st(n); if s == null: return
	var a := p2[i2]; i2 = (i2 + 1) % p2.size(); a.stream = s; a.volume_db = db; a.pitch_scale = pitch; a.bus = "UI" if n.begins_with("ui/") else "SFX"; a.play()
func at(n: String, pos: Vector3, db := 0.0, pitch := 1.0, far := 60.0, size := 9.0) -> void:
	var s := st(n); if s == null or not is_inside_tree(): return
	var cam := get_viewport().get_camera_3d(); if cam and cam.global_position.distance_to(pos) > far: return
	var a := p3[i3]; i3 = (i3 + 1) % p3.size(); a.stream = s; a.volume_db = db; a.unit_size = size; a.max_distance = far * 1.15; a.pitch_scale = pitch * randf_range(0.97, 1.03); a.global_position = pos; a.play()
func gun(pos: Vector3, id: String, sup: bool, loc: bool, m: Match) -> void:
	var w: Dictionary = DB.W.get(id, {}); var n := "gun/%s_sup" % id if sup else "gun/%s_%d" % [id, randi() % 3]; var tail := "gun/tail_%s%s" % [w.get("tail", "rifle"), "_in" if indoor > 0.5 else ""]
	if loc:
		ui(n, -4.0 if not sup else -8.0, randf_range(0.98, 1.02))
		if not sup: ui(tail, -11.0, randf_range(0.96, 1.04))
	else:
		at(n, pos, 5.0 if not sup else -9.0, 1.0, 150.0 if not sup else 24.0, 13.0); var k := "t%s" % (id); var t := Time.get_ticks_msec(); if not sup and t - int(last.get(k, 0)) > 130: last[k] = t; at(tail, pos, -1.0, 1.0, 170.0, 20.0)
func step(pos: Vector3, surf: String, db: float, loc := false) -> void:
	var k: String = {"concrete": "concrete", "asphalt": "concrete", "tile": "concrete", "rock": "concrete", "metal": "metal", "wood": "wood", "sand": "sand", "dirt": "dirt", "gravel": "gravel", "snow": "snow", "grass": "grass", "fabric": "dirt", "rubber": "dirt"}.get(surf, "concrete"); var n := "step/%s_%d" % [k, randi() % 5]
	if loc: ui(n, db, randf_range(0.93, 1.06))
	else: at(n, pos, db, 1.0, 30.0, 6.0)
func say(k: String, pri := false) -> void:
	if st("vo/" + k) == null: return
	if not vo.playing: _vo(k)
	elif pri: vo_q.push_front(k)
	elif vo_q.size() < 2 and not k in vo_q: vo_q.append(k)
func _vo(k: String) -> void: vo.stream = st("vo/" + k); vo.volume_db = 1.0; vo.play(); duck = 1.0
func _vo_next() -> void: if vo_q.size(): _vo(vo_q.pop_front())
func squad(voice: int, k: String, pos: Vector3, friendly: bool) -> void:
	var t := Time.get_ticks_msec() * 0.001; if t - sq_t < (2.2 if friendly else 1.2): return
	sq_t = t; if friendly: at("vo/sq%d_%s" % [voice % 3, k], pos, 6.0, 1.0, 45.0, 14.0)
func play_music(n: String, db := 0.0, loop := true) -> void:
	var s: AudioStreamOggVorbis = st("music/" + n); if s == null: return
	if music.playing and music.stream == s: return
	s.loop = loop; music.stream = s; music.volume_db = db; music.play()
func stop_music(t := 1.0) -> void: var tw := create_tween(); tw.tween_property(music, "volume_db", -50.0, t); tw.tween_callback(music.stop)
func ambience(n: String) -> void:
	for q in [[amb, "amb/" + n], [amb2, "amb/interior"]]: var s: AudioStreamOggVorbis = st(q[1]); if s: s.loop = true; q[0].stream = s; q[0].play()
func stop_ambience() -> void: amb.stop(); amb2.stop()
var hums := {}
## continuous layers (engine, wind, storm): call every frame with the wanted level, it fades out on its own
func hum(n: String, vol: float, pitch := 1.0) -> void:
	if not hums.has(n):
		if vol < 0.01: return
		var s: AudioStreamOggVorbis = st("amb/" + n); if s == null: return
		s.loop = true; var a := AudioStreamPlayer.new(); a.bus = "SFX"; a.stream = s; a.volume_db = -60.0; add_child(a); a.play(); hums[n] = [a, 0.0, 0.0]
	hums[n][1] = vol; hums[n][2] = 0.25; hums[n][0].pitch_scale = pitch
func _process(dt: float) -> void:
	for n in hums.keys():
		var h: Array = hums[n]; h[2] -= dt; var want: float = h[1] if h[2] > 0.0 else 0.0; var cur := db_to_linear(h[0].volume_db); cur = move_toward(cur, want, dt * 1.6); h[0].volume_db = linear_to_db(maxf(cur, 0.0001)); if h[2] < -2.0: h[0].queue_free(); hums.erase(n)
	amb.volume_db = linear_to_db(maxf(0.001, 0.85 - indoor * 0.62)); amb2.volume_db = linear_to_db(maxf(0.001, indoor * 0.8)); muffled = maxf(0.0, muffled - dt * 0.4); var si := AudioServer.get_bus_index("SFX"); var on := muffled > 0.02; if AudioServer.is_bus_effect_enabled(si, 0) != on: AudioServer.set_bus_effect_enabled(si, 0, on)
	if on: (AudioServer.get_bus_effect(si, 0) as AudioEffectLowPassFilter).cutoff_hz = lerpf(16000.0, 420.0, pow(muffled, 0.5))
