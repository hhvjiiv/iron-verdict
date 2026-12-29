extends RefCounted
## Operator roster: inspect in 3D, unlock with credits, equip.
var sel := ""
const BIO := {"vanguard": "Former mountain infantry. First through the breach, last on the helicopter.", "spectre": "Signals intelligence officer who prefers the lights off.", "crimson": "Street fighter turned shock trooper of the Crimson Order.", "warlord": "Commands from the front and expects everyone else to keep up.", "recon": "Long range patrol. Moves at dawn, reports at dusk, seen by nobody.", "frost": "Arctic warfare instructor. Finds minus thirty refreshing."}
const EMO := [["salute", "SALUTE"], ["fold_arms", "STAND"], ["victory", "VICTORY"], ["dance1", "DANCE"], ["wave", "WAVE"], ["clap", "CLAP"]]
func enter(_m: Menu) -> void: sel = Profile.d.op
func leave(m: Menu) -> void: m.stage.refresh()
func draw(m: Menu, b: Rect2) -> void:
	if sel == "": sel = Profile.d.op
	var x := b.position.x; var y := b.position.y; m.tx("OPERATORS", Vector2(x, y + 38), 46, UI.TXT, "h"); y += 58; var i := 0
	for k in Outfit.OPERATORS:
		var o: Dictionary = Outfit.OPERATORS[k]; var r := Rect2(x, y + i * 84, 340, 76); i += 1; var own: bool = k in Profile.d.ops; var on: bool = sel == k; var id: String = "op." + k; if m.hit(id, r): sel = k; m.stage.preview_op(k); m.stage.me.emote(["salute", "fold_arms", "victory"].pick_random())
		m.box(r, Color(UI.ACC, 0.14) if on else Color(0.07, 0.08, 0.09, 0.88).lerp(Color(0.14, 0.16, 0.18, 0.9), m.h(id)), 9, UI.ACC if on else UI.LINE); var cr: bool = String(o.faction).begins_with("Crimson"); m.rect(Rect2(r.position.x + 12, r.position.y + 14, 4, 48), UI.FOE if cr else UI.FRIEND); m.tx(o.title, r.position + Vector2(30, 38), 29, UI.TXT if own else UI.DIM, "hb"); m.tx(String(o.faction).to_upper(), r.position + Vector2(30, 60), 15, UI.DIM)
		if k == Profile.d.op: m.tx("ACTIVE", Vector2(r.end.x - 14, r.position.y + 34), 17, UI.ACC, "cb", 2)
		elif not own: m.ico("lock", Vector2(r.end.x - 26, r.position.y + 28), 20, UI.DIM)
	var o: Dictionary = Outfit.OPERATORS[sel]; var w := 340.0; x = b.end.x - w; y = b.position.y; m.tx(String(o.faction).to_upper(), Vector2(x, y + 24), 19, UI.FOE if String(o.faction).begins_with("Crimson") else UI.FRIEND); m.tx(o.title, Vector2(x - 2, y + 76), 58, UI.TXT, "h"); y = m.wrap(BIO[sel], Vector2(x, y + 108), w, 19, UI.DIM) + 16; m.tx("EMOTES", Vector2(x, y), 17, UI.DIM); y += 12
	for j in EMO.size(): if m.btn("op.e%d" % j, Rect2(x + (j % 2) * (w * 0.5 + 4), y + int(j / 2.0) * 50, w * 0.5 - 4, 44), EMO[j][1], false, "", 20): m.stage.me.emote(EMO[j][0])
	var own: bool = sel in Profile.d.ops; var br := Rect2(x, m.size.y - 104, w, 62)
	if own: if m.btn("op.eq", br, "ACTIVE" if sel == Profile.d.op else "SELECT", true, "check", 28, sel != Profile.d.op): Profile.d.op = sel; Profile.save(); m.stage.refresh(); m.stage.me.emote("salute"); Sfx.ui("ui/equip")
	if not own: if m.btn("op.buy", br, "RECRUIT   %s" % UI.num(o.price), true, "coin", 27, int(Profile.d.credits) >= int(o.price)): if Profile.buy(o.price, "credits", "op:" + sel): Sfx.ui("ui/buy"); m.toast(o.title + " joined your roster"); m.stage.me.emote("victory")
	m.tx("Drag to turn", Vector2(m.size.x * 0.5, m.size.y - 36), 17, UI.DIM, "b", 1)
