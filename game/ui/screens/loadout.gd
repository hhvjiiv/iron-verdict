extends RefCounted
## Loadouts, weapon inventory and gunsmith.
var slot := "primary"; var mode := "slots"; var cls := "AR"; var gs := "optic"; var hover := ""
const CL := ["AR", "SMG", "SR", "DMR", "SG", "LMG"]
func enter(m: Menu) -> void: mode = "slots"; slot = "primary"; m.stage.gun_x = 0.0
func leave(_m: Menu) -> void: Profile.save()
func back(_m: Menu) -> bool:
	if mode != "slots": mode = "slots"; Profile.save(); return true
	return false
func lo() -> Dictionary: return Profile.d.loadouts[int(Profile.d.sel)]
func draw(m: Menu, b: Rect2) -> void:
	var L := lo(); var w: Dictionary = L.get(slot if slot in ["primary", "secondary"] else "primary"); if mode == "pick" and hover != "" and DB.W.has(hover): w = {"id": hover, "att": L[slot].att if L[slot].id == hover else {}, "camo": L[slot].camo if L[slot].id == hover else ""}
	m.stage.show_gun(w); m.stage.gun_x = lerpf(m.stage.gun_x, 0.0, 0.1)
	m.fade_x(Rect2(m.size.x - 560, 70, 560, m.size.y - 70), Color(0.02, 0.025, 0.03, 0.0), Color(0.02, 0.025, 0.03, 0.86)); m.fade_x(Rect2(0, 70, 520, m.size.y - 70), Color(0.02, 0.025, 0.03, 0.7), Color(0.02, 0.025, 0.03, 0.0))
	match mode:
		"slots": _slots(m, b, L)
		"pick": _pick(m, b, L)
		"smith": _smith(m, b, L)
		_: _list(m, b, L)
func _bars(m: Menu, r: Rect2, id: String, att: Dictionary, ref := {}) -> void:
	var v := DB.bars(id, att); var o := DB.bars(id, ref) if ref.size() or att.size() else v; var i := 0; if att.size() and ref.is_empty(): o = DB.bars(id, {})
	for k in v:
		var y := r.position.y + i * 34; i += 1; m.tx(k, Vector2(r.position.x, y + 16), 18, UI.DIM); var x := r.position.x + 116; var bw := r.size.x - 160; m.rect(Rect2(x, y + 6, bw, 8), Color(1, 1, 1, 0.12)); var a := m.ease_("bar" + k, v[k] / 100.0, 9.0); m.rect(Rect2(x, y + 6, bw * a, 8), UI.TXT); var d: float = v[k] - o[k]
		if absf(d) > 0.4: m.rect(Rect2(x + bw * minf(v[k], o[k]) / 100.0, y + 6, bw * absf(d) / 100.0, 8), Color(0.45, 0.95, 0.4) if d > 0 else UI.FOE); m.tx("%+d" % roundi(d), Vector2(r.end.x, y + 17), 17, Color(0.45, 0.95, 0.4) if d > 0 else UI.FOE, "cb", 2)
		else: m.tx(str(roundi(v[k])), Vector2(r.end.x, y + 17), 17, UI.DIM, "cb", 2)
func _head(m: Menu, b: Rect2, w: Dictionary) -> void:
	var W: Dictionary = DB.W[w.id]; var x := b.end.x - 400; m.tx(DB.CLASSES[W.c].to_upper(), Vector2(x, b.position.y + 20), 19, UI.ACC); m.tx(W.n, Vector2(x - 2, b.position.y + 68), 52, UI.TXT, "h"); m.wrap(W.d, Vector2(x, b.position.y + 96), 400, 18, UI.DIM); var q := Profile.w(w.id); var y := b.position.y + 156; m.tx("WEAPON LEVEL %d" % q.lv, Vector2(x, y), 19, UI.TXT, "cb"); m.tx("MAX" if q.lv >= 40 else "%d / %d" % [q.xp, DB.wxp_for(int(q.lv))], Vector2(b.end.x, y), 17, UI.DIM, "cm", 2); m.prog(Rect2(x, y + 8, 400, 5), 1.0 if q.lv >= 40 else q.xp / float(DB.wxp_for(int(q.lv)))); _bars(m, Rect2(x, y + 34, 400, 240), w.id, w.get("att", {}))
func _slots(m: Menu, b: Rect2, L: Dictionary) -> void:
	var x := b.position.x; var y := b.position.y; var P := Profile.d; m.tx("LOADOUT", Vector2(x, y + 38), 46, UI.TXT, "h")
	if m.btn("lo.ren", Rect2(x + 236, y + 4, 44, 40), "", false, "edit", 22): m.ask("Loadout name", L.name, 12, func(s: String) -> void: L.name = s.to_upper(); Profile.save())
	y += 56
	for s in [["primary", 104], ["secondary", 84]]:
		var r := Rect2(x, y, 380, s[1]); var id: String = "lo." + s[0]; var w: Dictionary = L[s[0]]; if m.hit(id, r):
			if slot == s[0]: mode = "pick"; cls = DB.W[w.id].c; hover = w.id
			slot = s[0]
		var on: bool = slot == s[0]; m.box(r, Color(UI.ACC, 0.13) if on else Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 9, UI.ACC if on else UI.LINE); m.tx(s[0].to_upper(), r.position + Vector2(16, 24), 16, UI.DIM); m.tx(DB.W[w.id].n, Vector2(x + 16, r.end.y - 14), 23, UI.TXT, "cb"); m.img(m.gun_tex(w.id), Rect2(r.end.x - 206, r.position.y + 10, 190, r.size.y - 20)); y += s[1] + 8
	var hw := 186.0
	for i in 2:
		var k: String = ["lethal", "tactical"][i]
		var r := Rect2(x + i * (hw + 8), y, hw, 70)
		var id := "lo." + k
		if m.hit(id, r): mode = k
		m.box(r, Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 8); m.ico({"frag": "grenade", "charge_s": "sticky", "knife": "melee"}.get(L[k], L[k]), Vector2(r.position.x + 34, r.get_center().y), 34); m.tx(k.to_upper(), r.position + Vector2(62, 27), 15, UI.DIM); m.tx(DB.EQUIP[L[k]].n, r.position + Vector2(62, 52), 19, UI.TXT, "cb")
	y += 78
	for i in 3:
		var r := Rect2(x + i * 126.6, y, 120, 74)
		var id := "lo.pk%d" % i
		var pk: String = L.perks[i] if i < L.perks.size() else ""
		if m.hit(id, r): mode = "perk%d" % i
		m.box(r, Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 8); m.tx("PERK %d" % (i + 1), Vector2(r.get_center().x, r.position.y + 24), 15, UI.DIM, "c", 1); m.tx(DB.PERKS[pk].n if pk != "" else "EMPTY", Vector2(r.get_center().x, r.position.y + 52), 18, UI.TXT, "cb", 1)
	var w: Dictionary = L[slot]; _head(m, b, w); var bx := b.end.x - 400; if m.btn("lo.smith", Rect2(bx, m.size.y - 176, 196, 58), "GUNSMITH", true, "gear", 24): mode = "smith"; gs = "optic"
	if m.btn("lo.change", Rect2(bx + 204, m.size.y - 176, 196, 58), "CHANGE", false, "swap", 24): mode = "pick"; cls = DB.W[w.id].c; hover = w.id
	var n: int = P.loadouts.size(); var tw := minf(190.0, (b.size.x - 40) / n)
	for i in n:
		var r := Rect2(m.size.x * 0.5 - n * tw * 0.5 + i * tw, m.size.y - 88, tw - 8, 56)
		var on: bool = int(P.sel) == i
		var id := "lo.t%d" % i
		if m.hit(id, r): P.sel = i; Profile.save(); m.stage.refresh()
		m.box(r, Color(UI.ACC, 0.18) if on else Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 7, UI.ACC if on else UI.LINE); m.tx(P.loadouts[i].name, r.get_center() + Vector2(0, 8), 21, UI.TXT if on else UI.DIM, "cb", 1)
func _pick(m: Menu, b: Rect2, L: Dictionary) -> void:
	var x := b.position.x; var y := b.position.y; if m.btn("pk.b", Rect2(x, y, 46, 42), "", false, "back", 22): mode = "slots"; return
	m.tx("SELECT " + slot.to_upper(), Vector2(x + 62, y + 34), 32, UI.TXT, "hb"); y += 54; var ids: Array = DB.W.keys().filter(func(k: String) -> bool: return (DB.W[k].c == "PST") if slot == "secondary" else DB.W[k].c == cls)
	if slot == "primary":
		var ni := m.seg("pk.c", Rect2(x, y, 452, 44), CL, maxi(0, CL.find(cls)), 20)
		if CL[ni] != cls: cls = CL[ni]; hover = ""
		y += 54
	var r := Rect2(x, y, 452, m.size.y - y - 40); m.scroll("pk." + cls + slot, r, ids.size() * 104.0, func() -> void:
		for i in ids.size():
			var k: String = ids[i]; var q := Rect2(x, y + i * 104, 452, 96); var ok := Profile.has_weapon(k); var eq: bool = L[slot].id == k; var id := "pk." + k; if m.hit(id, q): hover = k
			var on: bool = hover == k; m.box(q, Color(UI.ACC, 0.13) if on else Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 9, UI.ACC if on else UI.LINE); m.img(m.gun_tex(k), Rect2(q.position + Vector2(12, 14), Vector2(200, 68)), Color.WHITE if ok else Color(0.35, 0.35, 0.35)); m.tx(DB.W[k].n, q.position + Vector2(226, 42), 24, UI.TXT if ok else UI.DIM, "cb"); m.tx(("EQUIPPED" if eq else "LEVEL %d" % Profile.wlevel(k)) if ok else "UNLOCKS AT LEVEL %d" % DB.W[k].lv, q.position + Vector2(226, 68), 17, UI.ACC if eq else UI.DIM); if not ok: m.ico("lock", Vector2(q.end.x - 26, q.position.y + 28), 22, UI.DIM))
	if hover != "" and DB.W.has(hover):
		_head(m, b, {"id": hover, "att": L[slot].att if L[slot].id == hover else {}}); var ok := Profile.has_weapon(hover); var price: int = 800 + int(DB.W[hover].lv) * 260; var bx := b.end.x - 400
		if ok: if m.btn("pk.eq", Rect2(bx, m.size.y - 96, 400, 60), "EQUIPPED" if L[slot].id == hover else "EQUIP", true, "check", 28, L[slot].id != hover): L[slot] = {"id": hover, "att": {}, "camo": ""}; Sfx.ui("ui/equip"); mode = "slots"; Profile.save(); m.stage.refresh()
		if not ok: if m.btn("pk.buy", Rect2(bx, m.size.y - 96, 400, 60), "UNLOCK NOW   %s" % UI.num(price), true, "coin", 26, int(Profile.d.credits) >= price): if Profile.buy(price, "credits", hover): Sfx.ui("ui/buy"); m.toast(DB.W[hover].n + " unlocked")
func _smith(m: Menu, b: Rect2, L: Dictionary) -> void:
	var w: Dictionary = L[slot]; var x := b.position.x; var y := b.position.y; if m.btn("gs.b", Rect2(x, y, 46, 42), "", false, "back", 22): mode = "slots"; Profile.save(); m.stage.refresh(); return
	m.tx("GUNSMITH", Vector2(x + 62, y + 34), 32, UI.TXT, "hb"); y += 54; var c: String = DB.W[w.id].c; var sl: Array = DB.SLOTS.filter(func(s: String) -> bool: return DB.A.values().any(func(a: Dictionary) -> bool: return a.slot == s and c in a.get("for", []))) + ["camo"]
	for i in sl.size():
		var s: String = sl[i]; var r := Rect2(x, y + i * 62, 190, 56); var on := gs == s; var id := "gs." + s; if m.hit(id, r): gs = s
		var cur: String = w.camo if s == "camo" else w.att.get(s, ""); m.box(r, Color(UI.ACC, 0.15) if on else Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 7, UI.ACC if on else UI.LINE); m.tx("CAMOUFLAGE" if s == "camo" else DB.SLOT_NAMES[s], r.position + Vector2(14, 23), 16, UI.DIM); m.tx((DB.CAMO[cur][0] if s == "camo" else DB.A[cur].n) if cur != "" and cur != "none" else "Standard", r.position + Vector2(14, 45), 20, UI.TXT, "cb")
	var ops: Array = [""] + (DB.CAMO.keys() if gs == "camo" else DB.A.keys().filter(func(a: String) -> bool: return DB.A[a].slot == gs and c in DB.A[a].get("for", []))); var ox := x + 202; var r2 := Rect2(ox, y, 268, m.size.y - y - 40)
	m.scroll("gs.l" + gs, r2, ops.size() * 72.0, func() -> void:
		for i in ops.size():
			var a: String = ops[i]; var q := Rect2(ox, y + i * 72, 268, 66); var ok := a == "" or (Profile.has_camo(w.id, a) if gs == "camo" else Profile.has_att(w.id, a)); var cur: String = w.camo if gs == "camo" else w.att.get(gs, ""); var on: bool = cur == a; var id := "gs.o" + gs + a
			if m.hit(id, q, "ui/equip" if ok else "ui/error") and ok:
				if gs == "camo": w.camo = a
				elif a == "": w.att.erase(gs)
				else: w.att[gs] = a
			m.box(q, Color(UI.ACC, 0.15) if on else Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 7, UI.ACC if on else UI.LINE); var nm: String = "Standard" if a == "" else (DB.CAMO[a][0] if gs == "camo" else DB.A[a].n); m.tx(nm, q.position + Vector2(14, 28), 21, UI.TXT if ok else UI.DIM, "cb"); m.tx("Factory configuration" if a == "" else (("Weapon level %d" % (DB.CAMO[a][1] if gs == "camo" else DB.A[a].lv)) if not ok else ("Finish" if gs == "camo" else DB.A[a].d)), q.position + Vector2(14, 51), 15, UI.DIM, "b"); if not ok: m.ico("lock", Vector2(q.end.x - 22, q.position.y + 22), 18, UI.DIM))
	_head(m, b, w); m.tx("Drag to rotate", Vector2(m.size.x * 0.5, m.size.y - 40), 17, UI.DIM, "b", 1)
func _list(m: Menu, b: Rect2, L: Dictionary) -> void:
	var x := b.position.x; var y := b.position.y; if m.btn("ls.b", Rect2(x, y, 46, 42), "", false, "back", 22): mode = "slots"; return
	var perk := mode.begins_with("perk"); var pi := int(mode.substr(4)) if perk else 0; m.tx("PERK %d" % (pi + 1) if perk else mode.to_upper(), Vector2(x + 62, y + 34), 32, UI.TXT, "hb"); y += 60; var T: Dictionary = DB.PERKS if perk else DB.EQUIP; var ids := T.keys().filter(func(k: String) -> bool: return T[k].slot == (pi if perk else mode)); var i := 0
	for k in ids:
		var r := Rect2(x, y + i * 96, 452, 88); i += 1; var ok := Profile.unlocked(T, k); var cur: bool = (L.perks[pi] == k) if perk else L[mode] == k; var id: String = "ls." + k
		if m.hit(id, r, "ui/equip" if ok else "ui/error") and ok:
			if perk: L.perks[pi] = k
			else: L[mode] = k
			Profile.save(); mode = "slots"; return
		m.box(r, Color(UI.ACC, 0.15) if cur else Color(0.07, 0.08, 0.09, 0.9).lerp(Color(0.14, 0.16, 0.18, 0.95), m.h(id)), 9, UI.ACC if cur else UI.LINE); m.ico({"frag": "grenade", "charge_s": "sticky", "knife": "melee", "lightweight": "jump", "scavenger": "ammo", "flak": "shield", "ghost": "eye", "quickfix": "heart", "toughness": "helmet", "deadsilence": "slide", "fasthands": "use", "tracker": "target"}.get(k, k), Vector2(r.position.x + 44, r.get_center().y), 40, UI.TXT if ok else UI.DIM); m.tx(T[k].n, r.position + Vector2(88, 38), 25, UI.TXT if ok else UI.DIM, "cb"); m.tx(T[k].d if ok else "Unlocks at level %d" % T[k].lv, r.position + Vector2(88, 64), 17, UI.DIM, "b"); if not ok: m.ico("lock", Vector2(r.end.x - 28, r.position.y + 30), 22, UI.DIM)
