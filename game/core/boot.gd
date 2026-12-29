extends Node
## On the web the menu stage arrives as its own pack, so show progress before anything else.
func _ready() -> void:
	if OS.has_feature("web") and not Packs.has("lobby"):
		var l := CanvasLayer.new(); add_child(l); var c := Control.new(); c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); l.add_child(c); c.draw.connect(func() -> void: var s := c.size; c.draw_rect(Rect2(Vector2.ZERO, s), UI.BG); UI.text(c, "IRON VERDICT", s * 0.5 + Vector2(0, -8), 76, UI.TXT, "h", 1); c.draw_rect(Rect2(s.x * 0.5 - 200, s.y * 0.5 + 34, 400, 4), Color(1, 1, 1, 0.14)); c.draw_rect(Rect2(s.x * 0.5 - 200, s.y * 0.5 + 34, 400 * Packs.progress, 4), UI.ACC))
		var st := [false]; var job := func() -> void: await Packs.ensure("lobby"); st[0] = true
		job.call(); while not st[0]: c.queue_redraw(); await get_tree().process_frame
		l.queue_free()
	Game.boot.call_deferred()
