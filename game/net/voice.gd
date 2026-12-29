class_name VoiceChat
extends Node
## Team voice: microphone capture, 16 kHz IMA ADPCM (8 kB/s), relayed by the match server to teammates.
const RATE := 16000; const FRAME := 640
const STEP := [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]
const IDX := [-1, -1, -1, -1, 2, 4, 6, 8]
var net: NetSession; var m: Match; var talking := false; var speakers := {}; var cap: AudioEffectCapture; var mic: AudioStreamPlayer; var acc := PackedFloat32Array(); var pos := 0.0; var pred := 0; var idx := 0; var out := {}; var level := 0.0
func setup(mm: Match) -> void: m = mm; net = m.net; net.voice.connect(_rx)
func start_mic() -> void:
	if mic or DisplayServer.get_name() == "headless": return
	if OS.get_name() == "Android": OS.request_permission("RECORD_AUDIO")
	var b := AudioServer.get_bus_index("Mic")
	if b < 0: b = AudioServer.bus_count; AudioServer.add_bus(); AudioServer.set_bus_name(b, "Mic"); AudioServer.set_bus_mute(b, true); cap = AudioEffectCapture.new(); AudioServer.add_bus_effect(b, cap)
	else: cap = AudioServer.get_bus_effect(b, 0)
	mic = AudioStreamPlayer.new(); mic.stream = AudioStreamMicrophone.new(); mic.bus = "Mic"; add_child(mic); mic.play()
func talk(on: bool) -> void:
	if on and mic == null: start_mic()
	if on and not talking and cap: cap.clear_buffer(); acc.clear(); pred = 0; idx = 0
	talking = on
static func encode(s: PackedFloat32Array, st: Array) -> PackedByteArray:
	## st: [predictor, step index], updated in place. header repeats the state so packets decode on their own
	var o := PackedByteArray(); o.resize(3 + s.size() / 2); var p: int = st[0]; var ix: int = st[1]; o.encode_s16(0, p); o[2] = ix
	for i in s.size():
		var d := int(clampf(s[i], -1.0, 1.0) * 32767.0) - p; var n := 0; if d < 0: n = 8; d = -d
		var sp: int = STEP[ix]; var v := sp >> 3
		if d >= sp: n |= 4; d -= sp; v += sp
		if d >= sp >> 1: n |= 2; d -= sp >> 1; v += sp >> 1
		if d >= sp >> 2: n |= 1; v += sp >> 2
		p = clampi(p - v if n & 8 else p + v, -32768, 32767); ix = clampi(ix + IDX[n & 7], 0, 88)
		if i & 1: o[3 + (i >> 1)] |= n << 4
		else: o[3 + (i >> 1)] = n
	st[0] = p; st[1] = ix; return o
static func decode(b: PackedByteArray) -> PackedFloat32Array:
	var o := PackedFloat32Array(); if b.size() < 4: return o
	var p := b.decode_s16(0); var ix := mini(b[2], 88); o.resize((b.size() - 3) * 2)
	for i in o.size():
		var n := (b[3 + (i >> 1)] >> (4 if i & 1 else 0)) & 15; var sp: int = STEP[ix]; var v := sp >> 3; if n & 4: v += sp
		if n & 2: v += sp >> 1
		if n & 1: v += sp >> 2
		p = clampi(p - v if n & 8 else p + v, -32768, 32767); ix = clampi(ix + IDX[n & 7], 0, 88); o[i] = p / 32768.0
	return o
func _process(dt: float) -> void:
	for id in speakers.keys(): speakers[id] -= dt; if speakers[id] <= 0.0: speakers.erase(id)
	if not talking or cap == null: return
	var n := cap.get_frames_available(); if n <= 0: return
	var f := cap.get_buffer(n); var r := AudioServer.get_mix_rate() / RATE; while pos < f.size(): var i := int(pos); acc.append((f[i].x + f[i].y) * 0.5); pos += r
	pos -= f.size(); while acc.size() >= FRAME:
		var s := acc.slice(0, FRAME); acc = acc.slice(FRAME); var pk := 0.0; for v in s: pk = maxf(pk, absf(v))
		level = pk; if pk < 0.012 and not Settings.v.ptt: continue
		var st := [pred, idx]; var b := encode(s, st); pred = st[0]; idx = st[1]; net.send_voice(b)
func _rx(pid: int, b: PackedByteArray) -> void:
	if not Settings.v.get("voice", true): return
	speakers[pid] = 0.35; if not out.has(pid): var p := AudioStreamPlayer.new(); var g := AudioStreamGenerator.new(); g.mix_rate = RATE; g.buffer_length = 0.35; p.stream = g; p.bus = "Voice"; add_child(p); p.play(); out[pid] = p
	var pl: AudioStreamPlayer = out[pid]; if not pl.playing: pl.play()
	var pb: AudioStreamGeneratorPlayback = pl.get_stream_playback(); var s := decode(b); if pb == null or pb.get_frames_available() < s.size(): return
	var f := PackedVector2Array(); f.resize(s.size()); for i in s.size(): f[i] = Vector2(s[i], s[i])
	pb.push_buffer(f)
