extends Node
## Dedicated server. Either allocated for one match by the matchmaking service (cfg=<base64 json>) or a standalone rotation:
## godot --headless -- server port=8910 mode=tdm map=kasir
const ROT := ["tdm", "dom", "hp", "snd", "ffa"]
var m: Match; var net: NetSession; var c := {}; var port := 8910; var rot := 0; var expected: Array = []; var names: Array = []; var idle_t := 0.0; var over := false; var once := false; var stats_t := 0.0; var t := 0.0; var seats := {}; var first := -1.0
func _ready() -> void:
	Engine.max_fps = 60; var a: Dictionary = Game.args; port = int(a.get("port", "8910"))
	if a.has("cfg"): c = JSON.parse_string(Marshalls.base64_to_utf8(a.cfg)); once = true; expected = c.get("players", [])
	else: c = {"mode": a.get("mode", "tdm"), "map": a.get("map", "kasir"), "diff": a.get("diff", "regular"), "bots": true}
	net = NetSession.listen({"ws": port, "udp": port}); if net == null: print("FATAL cannot listen on ", port); get_tree().quit(2); return
	net.secret = c.get("secret", ""); net.verify = _verify; net.client_joined.connect(_join); net.client_left.connect(_leave); net.client_live.connect(func(cl: NetSession.Client) -> void: if cl.pawn: _enter(cl.pawn)) # nobody stands in the field while their game still loads
	print("READY port=%d mode=%s map=%s" % [port, c.mode, c.map]); _begin()
func _begin() -> void:
	over = false; seats.clear(); names = DB.BOT_NAMES.duplicate(); names.shuffle(); var k := c.duplicate(); k["dedicated"] = true; k["authority"] = true; k["warmup"] = 6.0; m = Match.new(); m.name = "Match"; Game.match_ = m; add_child(m); m.net = net; net.m = m; m.setup(k); m.finished.connect(_finished); var info: Dictionary = DB.MODES[c.mode]; var n: int = info.size; if c.get("bots", true):
		if info.teams == 2:
			for tm in 2: for i in n: _bot(tm)
		else: for i in n: _bot(i)
		for p in m.pawns.values(): m.respawn.call_deferred(p)
func _bot(team: int) -> Pawn:
	var ops := ["vanguard", "spectre", "recon"] if team == 0 else ["crimson", "warlord"]; if DB.MODES[c.mode].teams == 0: ops = ["vanguard", "spectre", "recon", "crimson", "warlord"]
	return m.add_pawn({"team": team, "name": names.pop_back() if names.size() else "Bot %d" % (randi() % 90 + 10), "bot": true, "op": ops[randi() % ops.size()], "diff": c.get("diff", "regular")})
func _verify(cl: NetSession.Client, h: Dictionary) -> bool:
	## matches handed out by the service only admit the people it issued tickets to
	if net.secret == "": return true
	var tk := String(h.get("ticket", "")).split("."); if tk.size() != 3: return false
	var want := Crypto.new().hmac_digest(HashingContext.HASH_SHA256, net.secret.to_utf8_buffer(), ("%s.%s.%s" % [c.get("id", ""), cl.uid, tk[1]]).to_utf8_buffer()).hex_encode(); return tk[0] == cl.uid and tk[2] == want and int(tk[1]) > int(Time.get_unix_time_from_system())
func _join(cl: NetSession.Client) -> void:
	var info: Dictionary = DB.MODES[c.mode]; var team := 0; var hum := [0, 0]; for q in net.clients.values(): if q != cl and q.ok and q.pawn and q.pawn.team < 2: hum[q.pawn.team] += 1
	if info.teams == 2:
		team = 0 if hum[0] <= hum[1] else 1; for e in expected: if e.get("uid", "") == cl.uid: team = int(e.get("team", team))
	var drop: Pawn = null; for p in m.pawns.values(): if p.bot and (info.teams == 0 or p.team == team) and (drop == null or p.kills < drop.kills): drop = p
	if info.teams == 2 and drop == null and m.team_count(team) >= int(info.size) + 1: return
	var st: Array = seats.get(cl.uid, []); var tid := team
	if drop: tid = drop.team; m.remove_pawn(drop.id)
	elif info.teams == 0: tid = m.next_id + 100
	var lo := cl.loadout; var p := m.add_pawn({"team": tid if info.teams == 0 else team, "name": cl.name, "op": lo.get("op", "vanguard"), "loadout": lo}); cl.pawn = p; if first < 0.0: first = t
	if st.size(): p.kills = st[0]; p.deaths = st[1]; p.score = st[2]
	print("JOIN %s team=%d players=%d" % [cl.name, p.team, _humans()])
func _enter(p: Pawn) -> void:
	if not is_instance_valid(p) or c.mode == "br" and m.state == "live": return
	if m.state == "warmup" or DB.MODES[c.mode].respawn > 0.0: m.respawn(p)
func _leave(cl: NetSession.Client) -> void:
	print("LEAVE %s in=%dkB corrections-strikes=%d" % [cl.name, cl.link.bytes_in / 1024, cl.strikes]); var p := cl.pawn; if p == null or not is_instance_valid(p) or not m.pawns.has(p.id): return
	seats[cl.uid] = [p.kills, p.deaths, p.score]; var tm := p.team; m.remove_pawn(p.id); if c.get("bots", true) and not over and c.mode != "br": var b := _bot(tm); if DB.MODES[c.mode].respawn > 0.0: m.respawn(b)
func _humans() -> int:
	var n := 0
	for q in net.clients.values(): n += int(q.ok)
	return n
func _physics_process(dt: float) -> void:
	if m == null: return
	t += dt; stats_t += dt; if stats_t > 20.0: stats_t = 0.0; print("STAT t=%.0f state=%s humans=%d score=%s phys=%.2fms out=%dkB" % [t, m.state, _humans(), m.mode.score, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, net.links.reduce(func(s: int, l: NetLink) -> int: return s + l.bytes_out, 0) / 1024])
	if m.state == "warmup" and expected.size() and _humans() < expected.size() and (first < 0.0 or t - first < 25.0): m.state_t = 0.0 # the rest of a party may still be downloading the map
	idle_t = idle_t + dt if _humans() == 0 else 0.0; if once and idle_t > (40.0 if first >= 0.0 else 240.0): print("EMPTY"); get_tree().quit()
	if not once and _humans() == 0 and m.state == "warmup": m.state_t = 0.0     # nobody here, hold the countdown
func _finished(r: Dictionary) -> void:
	over = true; var list: Array = []; for q in net.clients.values():
		if not q.ok or q.pawn == null: continue
		var p: Pawn = q.pawn; var win: bool = r.winner == p.id if r.get("ffa", false) else r.winner == p.team; list.append({"uid": q.uid, "name": q.name, "level": q.level, "kills": p.kills, "deaths": p.deaths, "assists": p.assists, "score": p.score, "heads": p.heads, "win": win, "draw": not r.get("ffa", false) and r.winner == -1, "team": p.team, "strikes": q.strikes, "acc": p.shots_hit / maxf(1.0, p.shots), "place": r.get("places", {}).get(p.id, 0)})
	print("RESULT ", JSON.stringify(r)); if c.has("report"): _report(list)
	await get_tree().create_timer(14.0).timeout; if once: get_tree().quit(); return
	for q in net.clients.values(): net._drop(q.link, q.peer, "match over")
	m.queue_free(); await get_tree().process_frame; rot += 1; if not Game.args.has("mode"): c.mode = ROT[rot % ROT.size()]
	if not Game.args.has("map"): var L := Packs.list(); c.map = L[rot % L.size()]
	t = 0.0; _begin()
func _report(list: Array) -> void:
	var h := HTTPRequest.new(); add_child(h); var body := JSON.stringify({"id": c.id, "mode": c.mode, "map": c.map, "ranked": c.get("ranked", false), "players": list}); h.request(c.report, ["Content-Type: application/json", "X-Signature: " + Crypto.new().hmac_digest(HashingContext.HASH_SHA256, net.secret.to_utf8_buffer(), body.to_utf8_buffer()).hex_encode()], HTTPClient.METHOD_POST, body); var res: Array = await h.request_completed; print("REPORT ", res[1])
