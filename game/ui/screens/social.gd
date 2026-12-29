extends RefCounted
## Friends, party and private matches.
var tab := 0; var cfg := {"mode": "tdm", "map": "kasir", "bots": true, "diff": "regular", "limit": 0}
func draw(m: Menu, b: Rect2) -> void:
	tab = m.seg("so", Rect2(b.position, Vector2(560, 50)), ["FRIENDS", "PARTY", "PRIVATE MATCH"], tab, 21); m.tx({"on": "CONNECTED", "connecting": "CONNECTING", "off": "OFFLINE"}[Online.state], Vector2(b.end.x, b.position.y + 34), 21, UI.ACC if Online.on() else UI.DIM, "cb", 2); var r := Rect2(b.position.x, b.position.y + 66, b.size.x, m.size.y - b.position.y - 100)
	if not Online.on() and tab < 2: _off(m, r); return
	match tab:
		0: _friends(m, r)
		1: _party(m, r)
		2: _room(m, r)
func _off(m: Menu, r: Rect2) -> void:
	m.box(r, Color(0.06, 0.07, 0.08, 0.9), 12); var c := r.get_center(); m.ico("wifi", c + Vector2(0, -90), 72, UI.DIM); m.tx("The matchmaking service is not reachable", c + Vector2(0, -20), 28, UI.TXT, "cb", 1); m.tx("Friends, parties and live matches need a running server. Practice, ranked against AI and all progression keep working offline.", c + Vector2(0, 14), 19, UI.DIM, "b", 1); if m.btn("so.re", Rect2(c.x - 230, c.y + 44, 220, 56), "RETRY", true, "refresh"): Online.open(true)
	if m.btn("so.ad", Rect2(c.x + 10, c.y + 44, 220, 56), "SET ADDRESS", false, "edit"): m.ask("Matchmaking address", String(Settings.v.server), 120, func(s: String) -> void: Settings.set_v("server", s); Online.close(); Online.open(true))
func _friends(m: Menu, r: Rect2) -> void:
	m.box(Rect2(r.position, Vector2(r.size.x, 76)), Color(0.06, 0.07, 0.08, 0.9), 10); m.tx("YOUR TAG", r.position + Vector2(20, 30), 17, UI.DIM); m.tx("%s#%s" % [Profile.d.name, String(Profile.d.uid).left(5).to_upper()], r.position + Vector2(20, 60), 27, UI.TXT, "cb"); if m.btn("fr.add", Rect2(r.end.x - 240, r.position.y + 12, 224, 52), "ADD FRIEND", true, "plus", 23): m.ask("Friend tag, for example Rook#4F2A1", "", 24, func(s: String) -> void: Online.add_friend(s))
	var L: Array = []; for q in Online.requests: L.append({"req": true, "uid": q.uid, "name": q.name})
	for q in Online.invites: L.append({"inv": q, "name": q.name})
	L.append_array(Online.friends); var q := Rect2(r.position.x, r.position.y + 88, r.size.x, r.size.y - 88); if L.is_empty(): m.tx("Nobody here yet. Share your tag to connect.", q.get_center(), 23, UI.DIM, "b", 1); return
	m.scroll("fr.l", q, L.size() * 72.0, func() -> void:
		for i in L.size():
			var f: Dictionary = L[i]; var y := q.position.y + i * 72; m.box(Rect2(q.position.x, y, q.size.x, 64), Color(0.06, 0.07, 0.08, 0.9), 8); m.disc(Vector2(q.position.x + 28, y + 32), 7, UI.ACC if f.has("req") or f.has("inv") else (Color(0.35, 0.95, 0.45) if f.get("online", false) else Color(0.4, 0.4, 0.4))); m.tx(f.name, Vector2(q.position.x + 52, y + 41), 26, UI.TXT, "cb"); m.tx("wants to be friends" if f.has("req") else ("invited you to a %s" % f.inv.kind if f.has("inv") else ("LV %d   %s" % [f.get("level", 1), f.get("status", "offline")])), Vector2(q.position.x + 300, y + 40), 19, UI.DIM, "b"); var bx := q.end.x - 176
			if f.has("req"): if m.btn("fr.ac" + f.uid, Rect2(bx, y + 9, 164, 46), "ACCEPT", true, "check", 21): Online.accept_friend(f.uid)
			if f.has("inv"): if m.btn("fr.jn%d" % i, Rect2(bx, y + 9, 164, 46), "JOIN", true, "check", 21): Online.accept(f.inv)
			if f.has("uid") and not f.has("req"): if m.btn("fr.iv" + f.uid, Rect2(bx, y + 9, 164, 46), "INVITE", false, "plus", 21, f.get("online", false)): Online.invite(f.uid); m.toast("Invite sent to " + f.name)
			if f.has("uid") and not f.has("req"): if m.btn("fr.rm" + f.uid, Rect2(bx - 56, y + 9, 48, 46), "", false, "close", 18): Online.remove_friend(f.uid))
func _party(m: Menu, r: Rect2) -> void:
	var mem: Array = Online.party.get("members", []); if mem.is_empty(): mem = [{"uid": Profile.d.uid, "name": Profile.d.name, "level": Profile.d.level, "op": Profile.d.op}]
	var cw := (r.size.x - 36) / 4.0
	for i in 4:
		var q := Rect2(r.position.x + i * (cw + 12), r.position.y, cw, r.size.y - 80); var on := i < mem.size(); m.box(q, Color(0.06, 0.07, 0.08, 0.9) if on else Color(1, 1, 1, 0.03), 12, Color(UI.FRIEND, 0.5) if on else UI.LINE)
		if on: m.level_badge(Vector2(q.get_center().x, q.position.y + 100), 52, mem[i].get("level", 1)); m.tx(mem[i].name, Vector2(q.get_center().x, q.position.y + 196), 30, UI.TXT, "hb", 1); m.tx("PARTY LEADER" if Online.party.get("leader", Profile.d.uid) == mem[i].uid else "MEMBER", Vector2(q.get_center().x, q.position.y + 224), 18, UI.DIM, "c", 1)
		else: m.ico("plus", q.get_center(), 44, UI.DIM); if m.hit("pt%d" % i, q): tab = 0
	if m.btn("pt.lv", Rect2(r.position.x, r.end.y - 58, 220, 54), "LEAVE PARTY", false, "close", 22, mem.size() > 1): Online.leave_party()
	m.tx("Parties queue together and land on the same team.", Vector2(r.end.x, r.end.y - 24), 19, UI.DIM, "b", 2)
func _room(m: Menu, r: Rect2) -> void:
	var R := Online.room; var live := R.size() > 0; var host: bool = not live or R.get("host", "") == Profile.d.uid; if live: cfg = R.get("cfg", cfg)
	var lw := r.size.x * 0.56; m.box(Rect2(r.position, Vector2(lw, r.size.y)), Color(0.06, 0.07, 0.08, 0.9), 12); var x := r.position.x + 24; var y := r.position.y + 24; var w := lw - 48; var ch := false; var ms := ["tdm", "ffa", "dom", "hp", "snd"]; m.tx("MODE", Vector2(x, y + 14), 18, UI.DIM); var a := m.seg("rm.m", Rect2(x, y + 24, w, 48), ["TDM", "FFA", "DOM", "HARDPOINT", "S&D"], maxi(0, ms.find(cfg.mode)), 20); if host and ms[a] != cfg.mode: cfg.mode = ms[a]; ch = true
	y += 92
	m.tx("MAP", Vector2(x, y + 14), 18, UI.DIM)
	var maps := Packs.list()
	var cw := (w - (maps.size() - 1) * 10.0) / maxi(1, maps.size())
	for i in maps.size():
		var q := Rect2(x + i * (cw + 10), y + 24, cw, 104)
		var on: bool = cfg.map == maps[i]
		if m.hit("rm.p" + maps[i], q) and host: cfg.map = maps[i]; ch = true
		m.box(q, Color(0, 0, 0, 0.5), 7, UI.ACC if on else UI.LINE); m.cover(m.map_tex(maps[i]), q.grow(-2), Color.WHITE if on else Color(0.5, 0.5, 0.5)); m.fade_y(Rect2(q.position.x + 2, q.end.y - 44, q.size.x - 4, 42), Color(0, 0, 0, 0), Color(0, 0, 0, 0.85)); m.tx(DB.MAPS[maps[i]].n.split(" ")[0], Vector2(q.get_center().x, q.end.y - 12), 18, UI.TXT, "cb", 1)
	y += 150; m.tx("AI OPERATORS", Vector2(x, y + 34), 22); var bt := m.toggle("rm.b", Rect2(x + 180, y, 80, 54), cfg.bots); if host and bt != cfg.bots: cfg.bots = bt; ch = true
	var ks := DB.DIFF.keys(); var d := m.seg("rm.d", Rect2(x + 290, y + 6, w - 290, 44), ["ROOKIE", "REGULAR", "HARD", "VETERAN"], maxi(0, ks.find(cfg.diff)), 18); if host and ks[d] != cfg.diff: cfg.diff = ks[d]; ch = true
	if ch and live: Online.set_room(cfg)
	var bx := r.position.x + 24; var by := r.end.y - 78
	if live: if m.btn("rm.go", Rect2(bx, by, w * 0.5 - 6, 58), "START MATCH", true, "play", 26, host): Online.start_room()
	if live: if m.btn("rm.lv", Rect2(bx + w * 0.5 + 6, by, w * 0.5 - 6, 58), "LEAVE", false, "close", 24): Online.leave_room()
	if not live: if m.btn("rm.lo", Rect2(bx, by, w * 0.5 - 6, 58), "START WITH AI", not Online.on(), "play", 25): Game.start({"mode": cfg.mode, "map": cfg.map, "diff": cfg.diff, "private": true})
	if not live: if m.btn("rm.new", Rect2(bx + w * 0.5 + 6, by, w * 0.5 - 6, 58), "HOST ONLINE", Online.on(), "users", 25, Online.on()): Online.make_room(cfg)
	x = r.position.x + lw + 16
	w = r.end.x - x
	m.box(Rect2(x, r.position.y, w, r.size.y), Color(0.06, 0.07, 0.08, 0.9), 12)
	if not live:
		m.tx("JOIN WITH A CODE", Vector2(x + 24, r.position.y + 46), 24, UI.TXT, "cb")
		m.wrap("Ask the host for their five letter code. Private matches do not affect rank.", Vector2(x + 24, r.position.y + 78), w - 48, 19, UI.DIM)
		if m.btn("rm.jn", Rect2(x + 24, r.position.y + 140, w - 48, 58), "ENTER CODE", false, "lock", 25, Online.on()): m.ask("Room code", "", 5, func(s: String) -> void: Online.join_room(s))
		return
	m.tx("ROOM CODE", Vector2(x + 24, r.position.y + 40), 18, UI.DIM)
	m.tx(R.code, Vector2(x + 22, r.position.y + 104), 70, UI.ACC, "h")
	var L: Array = R.get("members", [])
	for i in L.size():
		var yy := r.position.y + 130 + i * 44
		if yy > r.end.y - 50: break
		m.box(Rect2(x + 20, yy, w - 40, 38), Color(1, 1, 1, 0.05), 6); m.tx(L[i].name, Vector2(x + 36, yy + 27), 22, UI.TXT, "cb"); m.tx("HOST" if L[i].uid == R.host else "LV %d" % L[i].get("level", 1), Vector2(x + w - 36, yy + 26), 18, UI.DIM, "cm", 2)
