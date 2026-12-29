extends RefCounted
## Fifty tiers earned by playing. The premium track opens with gold, which is only ever earned in game.
const COST := 500
static func reward(i: int, prem: bool) -> Dictionary:
	if prem:
		match i:
			1: return {"k": "op", "id": "recon", "n": "OSPREY"}
			10: return {"k": "camo", "id": "crimson", "n": "CRIMSON"}
			20: return {"k": "camo", "id": "bluetiger", "n": "BLUE TIGER"}
			25: return {"k": "op", "id": "warlord", "n": "KOVACH"}
			30: return {"k": "camo", "id": "magma", "n": "MAGMA"}
			40: return {"k": "camo", "id": "platinum", "n": "PLATINUM"}
			50: return {"k": "op", "id": "frost", "n": "VINTER"}
		if i % 5 == 0: return {"k": "gold", "v": 60, "n": "60 GOLD"}
		return {"k": "cr", "v": 220 + i * 6, "n": "%d CR" % (220 + i * 6)} if i % 2 else {"k": "boost", "v": 1, "n": "2X XP"}
	match i:
		5: return {"k": "camo", "id": "digital", "n": "DIGITAL"}
		15: return {"k": "camo", "id": "tiger", "n": "TIGER"}
		35: return {"k": "camo", "id": "carbon", "n": "CARBON"}
		50: return {"k": "gold", "v": 300, "n": "300 GOLD"}
	if i % 10 == 0: return {"k": "gold", "v": 50, "n": "50 GOLD"}
	return {"k": "cr", "v": 120 + i * 4, "n": "%d CR" % (120 + i * 4)} if i % 2 == 0 else {}
func key(i: int, p: bool) -> String: return ("p%d" if p else "f%d") % i
func can(i: int, p: bool) -> bool: return i <= Profile.pass_level() and not key(i, p) in Profile.d.pass_claim and reward(i, p).size() > 0 and (not p or Profile.d.premium)
func claimable() -> int:
	var n := 0; for i in range(1, 51): n += int(can(i, false)) + int(can(i, true))
	return n
func claim(m: Menu, i: int, p: bool) -> void:
	var r := reward(i, p); Profile.d.pass_claim.append(key(i, p)); match r.k:
		"cr": Profile.d.credits += int(r.v)
		"gold": Profile.d.gold += int(r.v)
		"boost": Profile.d.boost = int(Profile.d.get("boost", 0)) + 1
		"op": if not r.id in Profile.d.ops: Profile.d.ops.append(r.id)
		"camo": Profile.d.owned.append("*:" + r.id)
	Profile.save(); Sfx.ui("ui/unlock"); m.toast("Tier %d   %s" % [i, r.n])
func enter(m: Menu) -> void: m.scrolls["bp"] = {"y": maxf(0.0, (Profile.pass_level() - 3) * 156.0), "v": 0.0, "r": Rect2(), "h": 0.0, "vert": false, "f": 0}
func draw(m: Menu, b: Rect2) -> void:
	var x := b.position.x; var y := b.position.y; var L := Profile.pass_level(); m.tx("FIRST SENTENCE", Vector2(x, y + 44), 56, UI.TXT, "h"); m.tx("SEASON 1   /   %d DAYS LEFT" % maxi(0, 90 - int(Time.get_unix_time_from_system() / 86400.0) % 90), Vector2(x + 2, y + 72), 20, UI.ACC); m.tx("TIER", Vector2(x + 520, y + 22), 18, UI.DIM); m.tx(str(L), Vector2(x + 518, y + 74), 62, UI.TXT, "cx"); var pw := maxf(200.0, b.size.x - 1010); var into := fmod(Profile.d.pass_xp, 2400.0); m.prog(Rect2(x + 610, y + 44, pw, 9), into / 2400.0 if L < 50 else 1.0); m.tx("%s / 2,400 XP" % UI.num(int(into)) if L < 50 else "COMPLETE", Vector2(x + 610, y + 30), 18, UI.DIM, "cm")
	if not Profile.d.premium: if m.btn("bp.buy", Rect2(b.end.x - 330, y + 8, 330, 62), "UNLOCK PREMIUM   %d" % COST, true, "gold", 25, int(Profile.d.gold) >= COST): if Profile.buy(COST, "gold", "premium"): Sfx.ui("ui/levelup"); m.toast("Premium track unlocked")
	if Profile.d.premium: m.box(Rect2(b.end.x - 330, y + 8, 330, 62), Color(UI.GOLD, 0.14), 8, UI.GOLD); m.tx("PREMIUM ACTIVE", Vector2(b.end.x - 165, y + 48), 25, UI.GOLD, "cb", 1)
	y += 104; var hh := m.size.y - y - 120; var ch := (hh - 58) * 0.5; m.tx("FREE", Vector2(x, y + ch * 0.5), 20, UI.DIM, "cb"); m.tx("PREMIUM", Vector2(x, y + ch + 58 + ch * 0.5), 20, UI.GOLD, "cb"); var r := Rect2(x + 92, y, b.size.x - 92, hh)
	m.scroll("bp", r, 50 * 156.0, func() -> void:
		m.rect(Rect2(r.position.x, y + ch + 27, 50 * 156.0, 5), Color(1, 1, 1, 0.12)); m.rect(Rect2(r.position.x, y + ch + 27, (L - 1 + into / 2400.0) * 156.0 + 74, 5), UI.ACC)
		for i in range(1, 51):
			var cx := r.position.x + (i - 1) * 156.0; if not m.seen(Rect2(cx, y, 156, hh)): continue
			m.disc(Vector2(cx + 74, y + ch + 29), 19, UI.ACC if i <= L else Color(0.16, 0.18, 0.2)); m.tx(str(i), Vector2(cx + 74, y + ch + 37), 22, Color(0.06, 0.075, 0.03) if i <= L else UI.DIM, "cx", 1)
			for p in 2:
				var w := reward(i, p == 1); var q := Rect2(cx, y if p == 0 else y + ch + 58, 148, ch); if w.is_empty(): m.box(q, Color(1, 1, 1, 0.02), 8, Color(1, 1, 1, 0.04)); continue
				var got: bool = key(i, p == 1) in Profile.d.pass_claim; var ok := can(i, p == 1); var id := "bp%d.%d" % [p, i]; if m.hit(id, q, "") and ok: claim(m, i, p == 1)
				var big: bool = w.k in ["op", "camo"]; m.box(q, Color(UI.GOLD if p else UI.TXT, 0.10 if big else 0.05) if not ok else Color(UI.ACC, 0.20 + 0.1 * sin(m.t * 4.0)), 8, UI.ACC if ok else (Color(UI.GOLD, 0.4) if p else UI.LINE)); m.ico({"cr": "coin", "gold": "gold", "boost": "chevron", "op": "helmet", "camo": "star"}[w.k], Vector2(q.get_center().x, q.position.y + ch * 0.40), ch * (0.46 if big else 0.36), (UI.GOLD if w.k == "gold" or p else UI.TXT) if not got else UI.DIM); m.tx(w.n, Vector2(q.get_center().x, q.end.y - 16), 19, UI.TXT if not got else UI.DIM, "cb", 1)
				if got: m.ico("check", Vector2(q.end.x - 20, q.position.y + 20), 22, UI.ACC)
				elif p == 1 and not Profile.d.premium: m.ico("lock", Vector2(q.end.x - 20, q.position.y + 20), 18, UI.DIM)
	, false)
	var n := claimable(); if m.btn("bp.all", Rect2(b.end.x - 260, m.size.y - 88, 260, 54), "CLAIM ALL  %d" % n, true, "check", 23, n > 0):
		for i in range(1, 51): for p in [false, true]: if can(i, p): claim(m, i, p)
	m.tx("Every match earns tier progress. Gold comes from achievements and pass tiers, never from purchases.", Vector2(x, m.size.y - 54), 18, UI.DIM, "b")
