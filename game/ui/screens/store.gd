extends RefCounted
## Daily rotating shop. In game currency only.
func offers() -> Array:
	var r := RandomNumberGenerator.new(); r.seed = int(Profile.d.daily.day) * 7919 + 11; var o: Array = []; var ops := Outfit.OPERATORS.keys().filter(func(k: String) -> bool: return int(Outfit.OPERATORS[k].price) > 0); var k: String = ops[r.randi() % ops.size()]; o.append({"t": "op", "id": k, "n": Outfit.OPERATORS[k].title, "s": "OPERATOR", "p": int(Outfit.OPERATORS[k].price * 0.8), "c": "credits", "item": "op:" + k}); var cam := ["gold", "magma", "bluetiger", "crimson", "platinum", "carbon", "diamond", "tiger"]; var ws := DB.W.keys()
	for i in 5: var c: String = cam[r.randi() % cam.size()]; var w: String = ws[r.randi() % ws.size()]; o.append({"t": "camo", "id": w, "camo": c, "n": DB.W[w].n, "s": DB.CAMO[c][0].to_upper() + " FINISH", "p": 60 + DB.CAMO[c][1] * 4 if i < 2 else 500 + DB.CAMO[c][1] * 45, "c": "gold" if i < 2 else "credits", "item": w + ":" + c})
	o.append({"t": "boost", "n": "DOUBLE XP", "s": "NEXT 3 MATCHES", "p": 700, "c": "credits", "item": "boost"}); return o
func owned(o: Dictionary) -> bool: return (o.id in Profile.d.ops) if o.t == "op" else (false if o.t == "boost" else o.item in Profile.d.owned)
var cards := {}; var vp: SubViewport; var busy := false; var q: Array = []
func enter(m: Menu) -> void:
	for o in offers(): if o.t == "camo" and not cards.has(o.item): q.append(o)
	_render(m)
func _render(m: Menu) -> void:
	## finishes are photographed once from the real model so the card shows exactly what is equipped
	if busy or q.is_empty(): return
	busy = true; vp = SubViewport.new(); vp.size = Vector2i(640, 260); vp.transparent_bg = true; vp.world_3d = m.stage.get_world_3d(); vp.msaa_3d = Viewport.MSAA_4X; m.add_child(vp); var c := Camera3D.new(); c.projection = Camera3D.PROJECTION_ORTHOGONAL; c.near = 0.01; c.far = 3.0; c.cull_mask = 1 << 5; var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0, 0, 0, 0); e.tonemap_mode = Environment.TONE_MAPPER_LINEAR; c.environment = e; vp.add_child(c)
	while q.size():
		var o: Dictionary = q.pop_front(); var g := GunModel.new(); m.stage.add_child(g); g.build(o.id, {}, o.camo); g.position = Vector3(2.5, 1.5, 1.0); var lo := Vector3(9, 9, 9); var hi := -lo; for n in g.find_children("*", "MeshInstance3D", true, false): n.layers = 1 << 5; var b: AABB = n.global_transform * n.get_aabb(); lo = lo.min(b.position); hi = hi.max(b.end)
		for mt in g.mats: mt.set_shader_parameter("fill", 0.34)
		var mid := (lo + hi) * 0.5; c.global_position = mid + Vector3(1.2, 0, 0); c.rotation_degrees = Vector3(0, 90, 0); c.size = maxf((hi.z - lo.z) / 640.0 * 260.0, hi.y - lo.y) * 1.08; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; for _k in 3: await RenderingServer.frame_post_draw
		if not is_instance_valid(vp): return
		cards[o.item] = ImageTexture.create_from_image(vp.get_texture().get_image()); g.queue_free()
	vp.queue_free(); busy = false
func draw(m: Menu, b: Rect2) -> void:
	var x := b.position.x; var y := b.position.y; m.tx("STORE", Vector2(x, y + 40), 50, UI.TXT, "h"); m.tx("New stock every day at midnight. Everything here is bought with currency you earn by playing.", Vector2(x + 130, y + 36), 18, UI.DIM, "b"); y += 62; var L := offers(); var hh := m.size.y - y - 34; var fw := b.size.x * 0.30; _card(m, L[0], Rect2(x, y, fw, hh), 0, true); var gx := x + fw + 12; var cw := (b.end.x - gx - 24) / 3.0; var ch := (hh - 12) * 0.5
	for i in range(1, 7): _card(m, L[i], Rect2(gx + ((i - 1) % 3) * (cw + 12), y + int((i - 1) / 3.0) * (ch + 12), cw, ch), i, false)
func _card(m: Menu, o: Dictionary, r: Rect2, i: int, big: bool) -> void:
	var id := "st%d" % i; var own := owned(o); m.box(r, Color(0.085, 0.097, 0.11, 0.94), 10); m.hover(id + "h", r); m.fade_y(Rect2(r.position + Vector2(2, 2), Vector2(r.size.x - 4, r.size.y * 0.6)), Color(UI.GOLD if o.c == "gold" else UI.ACC, 0.10 + 0.06 * m.h(id + "h")), Color(0, 0, 0, 0))
	if o.t == "camo": m.img(cards.get(o.item, m.gun_tex(o.id)), Rect2(r.position + Vector2(18, 14), Vector2(r.size.x - 36, r.size.y - 128)))
	elif o.t == "op":
		var tex: Texture2D = m.op_tex(o.id)
		if tex: m.cover(tex, Rect2(r.position + Vector2(2, 10), Vector2(r.size.x - 4, r.size.y - 140)))
		else: m.ico("helmet", Vector2(r.get_center().x, r.position.y + r.size.y * 0.36), 150, Color(1, 1, 1, 0.5))
	else: m.ico("chevron", Vector2(r.get_center().x, r.position.y + (r.size.y - 110) * 0.5), 92, UI.ACC)
	m.tx(o.s, Vector2(r.position.x + 18, r.end.y - (106 if big else 96)), 17, UI.GOLD if o.c == "gold" else UI.ACC); m.tx(o.n, Vector2(r.position.x + 18, r.end.y - 68), 38 if big else 25, UI.TXT, "hb" if big else "cb"); if big: m.tx("20% OFF TODAY", Vector2(r.end.x - 18, r.position.y + 36), 20, UI.ACC, "cb", 2)
	if m.btn(id, Rect2(r.position.x + 14, r.end.y - 56, r.size.x - 28, 44), "OWNED" if own else UI.num(o.p), not own, "check" if own else ("gold" if o.c == "gold" else "coin"), 22, not own and int(Profile.d[o.c]) >= int(o.p)):
		if o.t == "boost": Profile.d[o.c] = int(Profile.d[o.c]) - int(o.p); Profile.d.boost = int(Profile.d.get("boost", 0)) + 3; Profile.save()
		else: Profile.buy(o.p, o.c, o.item)
		Sfx.ui("ui/buy"); m.toast(o.n + " added")
