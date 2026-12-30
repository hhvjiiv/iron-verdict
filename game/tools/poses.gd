extends SceneTree
## Bone matrices of the soldiers in many poses for tools/lining.py: godot --headless --fixed-fps 60 --path . --script res://tools/poses.gd -- out=<file.json> ops=vanguard,...
const MOVES := ["mantle", "climb", "ladder", "throw", "stab", "death_a", "death_b", "death_c", "death_d", "sprint", "crouch_idle", "crawl", "prone", "slide", "jump_air", "salute", "victory", "fist_pump", "wave", "clap", "dance1", "dance2", "fold_arms", "pushup", "kneel", "plant", "swim", "freefall", "glide"]
func _init() -> void: run.call_deferred()
func run() -> void:
	var a := {}; for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); a[kv[0]] = kv[1]
	var out := {}; var got := [null]
	for o in String(a.ops).split(","):
		var f = load("res://ui/stage.gd").Figure.new(); root.add_child(f); f.dress(o, {"id": "raven", "att": {}, "camo": ""}); f.set_process(false); var sk: Skeleton3D = f.sk; var L := []
		sk.skeleton_updated.connect(func() -> void:
			var r := PackedFloat32Array(); for i in sk.get_bone_count(): var t := sk.get_bone_global_pose(i) * sk.get_bone_global_rest(i).affine_inverse(); r.append_array([t.basis.x.x, t.basis.x.y, t.basis.x.z, t.basis.y.x, t.basis.y.y, t.basis.y.z, t.basis.z.x, t.basis.z.y, t.basis.z.z, t.origin.x, t.origin.y, t.origin.z])
			got[0] = r)
		var snap := func(n: String) -> void: L.append([n, Array(got[0])])
		f.rig.arms_w = 0.0; f.rig.aim_w = 0.0
		for n in MOVES:
			f.ap.play(n, 0.0); var len: float = f.ap.get_animation(n).length
			for k in 5: f.ap.seek(len * (0.1 + 0.2 * k), true); await process_frame; await process_frame; snap.call("%s_%d" % [n, k])
		f.ap.play("idle", 0.0); f.ap.seek(0.1, true); f.rig.arms_w = 1.0; f.rig.aim_w = 1.0
		for q in [["raven", 1.0, -1.0], ["raven", 0.0, -1.0], ["raven", 0.0, 0.2], ["raven", 0.0, 0.45], ["hornet", 0.0, 0.2], ["hornet", 0.0, 0.45], ["volk", 0.0, 0.2], ["warden", 0.0, -1.0], ["warden", 0.0, 0.45], ["rampart", 0.0, 0.2]]:
			f.dress(o, {"id": q[0], "att": {}, "camo": ""}); f.rig.low = q[1]; f.rig.reload = 1.0 if q[2] >= 0.0 else 0.0; f.rig.reload_u = maxf(q[2], 0.0); f.rig.pitch = 0.0; await process_frame; await process_frame; snap.call("%s_%.0f_%.2f" % q)
		for p in [-0.7, 0.7]: f.dress(o, {"id": "raven", "att": {}, "camo": ""}); f.rig.low = 0.0; f.rig.reload = 0.0; f.rig.pitch = p; await process_frame; await process_frame; snap.call("raven_pitch_%.1f" % p)
		out[o] = {"bones": Array(range(sk.get_bone_count()).map(func(i): return sk.get_bone_name(i))), "poses": L}; f.queue_free(); await process_frame
	FileAccess.open(a.out, FileAccess.WRITE).store_string(JSON.stringify(out)); print("[poses] ", out.size(), " soldiers, ", out.values()[0].poses.size(), " poses"); quit()
