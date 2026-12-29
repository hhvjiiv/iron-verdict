class_name Still
extends Control
## A drawing that seldom changes. It is painted into a texture when it does and costs one quad in every other frame.
## A display made of a hundred small shapes would be a hundred draws otherwise, more than the level behind it.
var face := Control.new(); var vp := SubViewport.new(); var spots: Array = [] ## the parts of the screen it covers
func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE; set_anchors_and_offsets_preset(PRESET_FULL_RECT); face.mouse_filter = MOUSE_FILTER_IGNORE
	vp.transparent_bg = true; vp.disable_3d = true; vp.gui_disable_input = true; vp.positional_shadow_atlas_size = 0; vp.render_target_update_mode = SubViewport.UPDATE_DISABLED; vp.add_child(face); add_child(vp)
	# what is painted on a clear texture already carries its own opacity
	var ma := CanvasItemMaterial.new(); ma.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA; material = ma
func grain() -> Vector2: return get_viewport().get_final_transform().get_scale() if is_inside_tree() else Vector2.ONE ## screen pixels per unit
func repaint() -> void:
	var k := grain(); var px := Vector2i((size * k).ceil()).max(Vector2i(8, 8)); if vp.size != px: vp.size = px
	vp.canvas_transform = Transform2D(0.0, k, 0.0, Vector2.ZERO); vp.oversampling_override = k.y; face.size = size; face.queue_redraw(); vp.render_target_update_mode = SubViewport.UPDATE_ONCE; queue_redraw()
## parts must not overlap, whatever lies in two of them would be drawn twice
func cover(parts: Array) -> void:
	spots = []
	for p in parts:
		var q: Rect2 = (p as Rect2).intersection(Rect2(Vector2.ZERO, size)); var again := q.has_area()
		while again:
			again = false
			for o in spots: if q.intersects(o): q = q.merge(o); spots.erase(o); again = true; break
		if q.has_area(): spots.append(q)
func _draw() -> void:
	var k := grain(); var t := vp.get_texture(); for r in spots: draw_texture_rect_region(t, r, Rect2(r.position * k, r.size * k))
