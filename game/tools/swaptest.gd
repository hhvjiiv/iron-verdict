extends Node
## a soldier at 16 m whose mesh is exchanged every frame: the picture must not jump. run through swaptest.tscn
var t := 0; var b: MeshInstance3D; var fm: Mesh; var mm: Mesh; var ap: AnimationPlayer; var shots: Array[Image] = []
func _ready() -> void:
	var s: Node3D = load("res://actors/models/vanguard.scn").instantiate(); add_child(s); b = s.get_node("Skeleton3D/Body"); fm = b.mesh; mm = load("res://actors/models/vanguard_mid.res"); var mat: ShaderMaterial = fm.surface_get_material(0).duplicate(); Outfit.apply(mat, "vanguard"); b.set_surface_override_material(0, mat)
	ap = AnimationPlayer.new(); s.add_child(ap); ap.root_node = NodePath(".."); ap.add_animation_library("", load("res://actors/anims.res")); ap.play("run"); ap.advance(0.21); ap.pause()
	var c := Camera3D.new(); add_child(c); c.fov = 30.0; c.position = Vector3(0, 1.1, 5.2); c.look_at(Vector3(0, 0.95, 0)); c.make_current(); var e := WorldEnvironment.new(); e.environment = Environment.new(); e.environment.background_mode = Environment.BG_COLOR; e.environment.background_color = Color(1, 0, 1); add_child(e)
func _process(_d: float) -> void:
	t += 1; if t < 20: return
	b.mesh = fm if t % 2 == 0 else mm; await RenderingServer.frame_post_draw; shots.append(get_viewport().get_texture().get_image())
	if shots.size() == 12:
		var g := func(im: Image) -> PackedByteArray: im.convert(Image.FORMAT_RGB8); return im.get_data()
		var ref: PackedByteArray = g.call(shots[0]); var line := []
		for im in shots:
			var q: PackedByteArray = g.call(im); var n := 0; var c := 0; for i in range(0, q.size(), 9): c += 1; n += int(absi(q[i] - ref[i]) + absi(q[i + 1] - ref[i + 1]) + absi(q[i + 2] - ref[i + 2]) > 90)
			line.append("%.2f%%" % (100.0 * n / c))
		print("SWAP differing from the first frame: ", ", ".join(line)); shots[0].save_png("/tmp/claude-0/s/552134498973/scratchpad/shots/sw0.png"); shots[1].save_png("/tmp/claude-0/s/552134498973/scratchpad/shots/sw1.png"); get_tree().quit()
