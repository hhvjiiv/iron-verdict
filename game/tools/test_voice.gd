extends Node
func _ready() -> void:
	var s := PackedFloat32Array(); for i in 6400: s.append(0.45 * sin(i * TAU * 220.0 / 16000.0) + 0.2 * sin(i * TAU * 730.0 / 16000.0))
	var st := [0, 0]; var o := PackedFloat32Array(); var n := 0; for k in 10: var b := VoiceChat.encode(s.slice(k * 640, k * 640 + 640), st); n += b.size(); o.append_array(VoiceChat.decode(b))
	var e := 0.0; var p := 0.0; for i in range(200, 6400): e += pow(o[i] - s[i], 2); p += s[i] * s[i]
	print("voice codec snr=%.1f dB  %.1f kB/s" % [10.0 * log(p / e) / log(10.0), n / 0.4 / 1000.0]); get_tree().quit()
