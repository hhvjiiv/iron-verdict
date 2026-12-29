extends Node
## Connection to the matchmaking service: identity, friends, party, queue, private rooms, leaderboards and profile sync.
## Everything degrades to local play with bots when no service answers.
signal changed
signal match_ready(info: Dictionary)
signal notice(text: String)
signal rated(change: int, list: Array)
var parting := "" # said by the menu once it is up again, after a match ended early
var ws: WebSocketPeer; var state := "off"; var why := ""; var url := ""; var t := 0.0; var retry := 0.0; var friends: Array = []; var party := {}; var invites: Array = []; var requests: Array = []; var queue := {}; var room := {}; var boards := {}; var rating := 0; var players := 0; var ping_t := 0.0; var ping := 0; var sent := 0; var waiting := {}; var rid := 1; var auto := true; var pause_ := 2.0; var session: NetSession
func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS
func on() -> bool: return state == "on"
func open(force := false) -> void:
	if state in ["on", "connecting"] and not force: return
	if force: auto = true; pause_ = 2.0
	waiting.erase("hello"); url = Settings.server(); if Game.args.has("backend"): url = Game.args.backend
	if url == "": state = "off"; return
	ws = WebSocketPeer.new(); ws.inbound_buffer_size = 1 << 18; if ws.connect_to_url(url) != OK: state = "off"; why = "bad address"; changed.emit(); return
	state = "connecting"; t = 0.0; changed.emit()
func close() -> void:
	auto = false; if ws: ws.close()
	ws = null; state = "off"; friends = []; party = {}; queue = {}; room = {}; changed.emit()
func send(m: Dictionary) -> void: if ws and ws.get_ready_state() == WebSocketPeer.STATE_OPEN: ws.send_text(JSON.stringify(m))
func _process(dt: float) -> void:
	if queue.size(): queue["t"] = float(queue.get("t", 0.0)) + dt
	if ws == null: # phones cut the line whenever the player looks at another app, so try again, ever more patiently
		if auto and url != "" and state == "off" and DisplayServer.get_name() != "headless":
			retry -= dt; if retry <= 0.0: pause_ = minf(pause_ * 1.6, 25.0); retry = pause_; open()
		return
	t += dt; ws.poll(); var s := ws.get_ready_state()
	if s == WebSocketPeer.STATE_OPEN:
		if state == "connecting" and not waiting.has("hello"): waiting["hello"] = true; send({"t": "hello", "uid": Profile.d.uid, "key": Profile.key(), "name": Profile.d.name, "level": Profile.d.level, "op": Profile.d.op, "rank": Profile.d.rank, "v": ProjectSettings.get_setting("application/config/version"), "web": Settings.web})
		while ws.get_available_packet_count() > 0:
			var m: Variant = JSON.parse_string(ws.get_packet().get_string_from_utf8()); if m is Dictionary: _rx(m)
		ping_t -= dt; if ping_t <= 0.0 and state == "on": ping_t = 5.0; sent = Time.get_ticks_msec(); send({"t": "ping"})
	elif s == WebSocketPeer.STATE_CLOSED or (state == "connecting" and t > 20.0): ws = null; retry = pause_; waiting.clear(); var was := state; state = "off"; why = "service unreachable"; queue = {}; room = {}; party = {}; changed.emit(); if was == "on": notice.emit("Connection to the service was lost")
func _rx(m: Dictionary) -> void:
	match m.get("t", ""):
		"bye": auto = false; notice.emit(String(m.get("m", ""))) # another device took over, or the account is not welcome
		"welcome": state = "on"; pause_ = 2.0; waiting.clear(); rating = int(m.get("rating", 1000)); friends = m.get("friends", []); requests = m.get("requests", []); players = int(m.get("online", 1)); if m.has("name"): Profile.d.name = m.name
		"pong": ping = Time.get_ticks_msec() - sent; players = int(m.get("online", players))
		"friends": friends = m.get("list", []); requests = m.get("requests", requests)
		"party": party = m.get("party", {}); if party == null: party = {}
		"invite": invites.append({"from": m.from, "name": m.name, "id": m.id, "kind": m.get("kind", "party"), "code": m.get("code", "")}); Sfx.ui("ui/match"); notice.emit("%s invited you" % m.name)
		"queue": queue = {} if m.get("off", false) else {"mode": m.mode, "t": queue.get("t", 0.0), "found": int(m.get("found", 1)), "need": int(m.get("need", 10)), "ranked": m.get("ranked", false)}
		"room": room = m.get("room", {}); if room == null: room = {}
		"board": boards[m.id] = m.list
		"match": queue = {}; Sfx.ui("ui/match"); match_ready.emit(m)
		"result":
			rating = int(m.get("rating", rating))
			if m.has("rank"):
				var got: Array = []; var ch: int = Profile.set_rank(int(m.rank), got)
				if Profile.d.history.size(): Profile.d.history[0]["rk"] = ch
				Profile.save(); rated.emit(ch, got)
		"err": notice.emit(String(m.get("m", "Request failed")))
	changed.emit()
# ---- requests
func find(mode: String, ranked: bool, map := "auto") -> void: queue = {"mode": mode, "t": 0.0, "found": 1, "need": 10, "ranked": ranked}; send({"t": "queue", "mode": mode, "ranked": ranked, "map": map, "fill": true}); changed.emit()
func cancel() -> void: queue = {}; send({"t": "unqueue"}); changed.emit()
func add_friend(n: String) -> void: send({"t": "friend_add", "tag": n})
func accept_friend(u: String) -> void: send({"t": "friend_accept", "uid": u})
func remove_friend(u: String) -> void: send({"t": "friend_del", "uid": u})
func invite(u: String) -> void: send({"t": "invite", "uid": u})
func accept(i: Dictionary) -> void: invites.erase(i); send({"t": "join_party" if i.kind == "party" else "room_join", "id": i.id, "code": i.get("code", "")})
func leave_party() -> void: send({"t": "leave_party"})
func make_room(c: Dictionary) -> void: send({"t": "room_new", "cfg": c})
func join_room(code: String) -> void: send({"t": "room_join", "code": code.to_upper()})
func set_room(c: Dictionary) -> void: send({"t": "room_cfg", "cfg": c})
func start_room() -> void: send({"t": "room_start"})
func leave_room() -> void: room = {}; send({"t": "room_leave"}); changed.emit()
func board(id: String) -> void: if not boards.has(id) or Time.get_ticks_msec() - int(waiting.get("b" + id, -60000)) > 15000: waiting["b" + id] = Time.get_ticks_msec(); send({"t": "board", "id": id})
func rename(n: String) -> void: send({"t": "rename", "name": n})
# ---- joining a server
## info: url, ticket, map, mode. the map is fetched first and the server entered last, or a slow download would look like a lost player
func connect_match(info: Dictionary) -> void: Game.start({"map": info.map, "mode": info.mode, "authority": false, "join": info})
## called by the loading screen. empty when it did not work out, the menu then says why
func enter_match(info: Dictionary) -> Dictionary:
	var link := NetLink.dial(info.url); if link == null: parting = "Could not open a connection to the match"; return {}
	var lo := Profile.loadout(); session = NetSession.join(link, {"name": Profile.d.name, "uid": Profile.d.uid, "level": Profile.d.level, "loadout": lo, "ticket": info.get("ticket", "")}); session.lost.connect(func(w: String) -> void: _lost.call_deferred(w)) # after the pump has finished, leaving frees the session
	var s := session; var t0 := Time.get_ticks_msec()
	while session == s and not s.dead and s.my_id == 0:
		s.poll(get_process_delta_time()); await get_tree().process_frame
		if session == s and Time.get_ticks_msec() - t0 > 20000: _lost("no answer")
	if session != s or s.dead: return {}
	var w := s.welcome; return {"map": w.map, "mode": w.mode_id, "net": s, "ranked": w.get("ranked", false), "warmup": w.get("warmup", 5.0), "ticket": info.get("ticket", "")}
func _lost(w: String) -> void:
	if session == null: return
	session = null; var say: String = {"version": "Your game version does not match the server", "full": "That match is full", "ticket": "The match ticket expired", "connection closed": "Connection to the match was lost", "no answer": "The match server did not answer"}.get(w, "Disconnected: " + w)
	if Game.match_ and is_instance_valid(Game.match_):
		if Game.match_.state != "end": parting = say; Game.goto_menu()
	elif Game.busy: parting = say
	else: notice.emit(say)
