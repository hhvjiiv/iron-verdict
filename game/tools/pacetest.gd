extends SceneTree
## Runs the smoothness control against made-up devices: godot --headless --path game --script res://tools/pacetest.gd
func _init() -> void:
	var bad := 0; seed(7)
	# name, cost of the processor per level, cost of the graphics chip per level at full resolution (ms), refresh ms, forced minimum ms, expected: tier range, scale range, frames per second
	var D := [["fast phone", [3, 4, 5, 6], [2, 3, 5, 7], 16.67, 0, [3, 3], [0.99, 1.0], 58], ["slow graphics chip", [4, 5, 6, 7], [8, 14, 24, 33], 16.67, 0, [2, 3], [0.62, 0.85], 55], ["very slow graphics chip", [4, 5, 6, 7], [16, 30, 60, 80], 16.67, 0, [0, 1], [0.62, 1.0], 50],
		["slow processor", [11, 14, 21, 25], [2, 3, 4, 5], 16.67, 0, [1, 1], [0.85, 1.0], 55], ["battery saver, 30 only", [4, 5, 6, 7], [2, 4, 7, 9], 16.67, 33.33, [3, 3], [0.99, 1.0], 29], ["hopeless", [40, 42, 44, 46], [5, 6, 8, 9], 16.67, 0, [0, 1], [0.62, 1.0], 18], ["just short of enough", [6, 7, 8, 8.5], [2, 4, 8, 9], 16.67, 0, [3, 3], [0.8, 0.98], 55], ["no fixed refresh", [4, 5, 6, 7], [6, 10, 18, 24], 0.0, 0, [2, 3], [0.62, 0.8], 50]]
	for d in D:
		Pace._limit = 0.0; var p := Pace.new(); p.start(1.0 / 58.0, 3, 1.0); var t := 0.0; var ch := 0; var last := 0.0; var late := 0.0; var ln := 0; var log := ""
		while t < 90.0:
			var ms: float = d[1][p.tier] + d[2][p.tier] * p.scale * p.scale; ms *= randf_range(0.96, 1.04); if randf() < 0.004: ms += 60.0
			ms = maxf(ms, d[4]); if d[3] > 0.0: ms = ceilf(ms / d[3] - 0.02) * d[3]
			t += ms / 1000.0; if p.step(ms / 1000.0): ch += 1; last = t; log += " %.0fs:%d/%.2f" % [t, p.tier, p.scale]
			if t > 45.0: late += ms; ln += 1
		var f := 1000.0 * ln / late; var ok: bool = p.tier >= d[5][0] and p.tier <= d[5][1] and p.scale >= d[6][0] - 0.005 and p.scale <= d[6][1] + 0.005 and f >= d[7]; bad += int(not ok)
		print("%s %-26s ends at level %d, resolution %.2f, %.0f frames a second, %d changes, last at %.0f s |%s" % ["ok  " if ok else "BAD ", d[0], p.tier, p.scale, f, ch, last, log.left(150)])
	print("all good" if bad == 0 else "%d wrong" % bad); quit(bad)
