extends Node
## Application flow: boot, menu, match, results. Also parses command line modes for servers and automated tests.
var match_: Match; var menu: Node; var last_result := {}; var cfg := {}; var args := {}; var fade: ColorRect; var layer: CanvasLayer; var busy := false
const LOBBY := "res://ui/menu.tscn"
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; for s in OS.get_cmdline_user_args(): var kv := s.split("=", true, 1); args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	layer = CanvasLayer.new(); layer.layer = 100; add_child(layer); fade = ColorRect.new(); fade.color = Color(0.03, 0.036, 0.043, 0); fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); fade.mouse_filter = Control.MOUSE_FILTER_IGNORE; layer.add_child(fade)
## Android back button or gesture: closes what is open, then opens the pause menu, never quits by surprise
func _notification(what: int) -> void:
	if what != NOTIFICATION_WM_GO_BACK_REQUEST or busy: return
	if match_ and match_.player: match_.player.hud.back()
	elif menu: menu.on_back()
func boot() -> void:
	get_tree().quit_on_go_back = false
	if args.has("lag"): var l := String(args.lag).split_floats(","); NetLink.sim = Vector3(l[0] / 1000.0, l[1] / 1000.0 if l.size() > 1 else 0.0, l[2] / 100.0 if l.size() > 2 else 0.0)
	if args.has("shots") or args.has("quit") or args.has("log") or args.has("trace"): var tst: Node = load("res://core/auto_test.gd").new(); add_child(tst)
	if args.has("soak"): var sk: Node = load("res://core/soak.gd").new(); add_child(sk)
	if args.has("server"): var s: Node = load("res://net/server_main.gd").new(); s.name = "Server"; get_tree().root.add_child.call_deferred(s); return
	if args.has("match"): start({"map": args.get("map", "kasir"), "mode": args.match, "diff": args.get("diff", "regular"), "auto": args.has("auto"), "warmup": float(args.get("warmup", "3")), "coach": args.has("coach")}); return
	goto_menu()
func goto_menu() -> void: await _fade(1.0); _clear(); get_tree().paused = false; menu = load(LOBBY).instantiate(); get_tree().root.add_child(menu); get_tree().current_scene = menu; await _fade(0.0)
func _clear() -> void:
	if match_: match_.queue_free(); match_ = null
	if menu: menu.queue_free(); menu = null
	Sfx.stop_ambience()
func _fade(a: float) -> void: var t := create_tween(); t.tween_property(fade, "color:a", a, 0.22); await t.finished
## c: map mode diff ranked team private net
func start(c: Dictionary) -> void:
	if DisplayServer.get_name() == "headless": c["dedicated"] = true
	if busy: return
	busy = true; cfg = c; await _fade(1.0); _clear(); var ld: Node = load("res://ui/loading.gd").new(); ld.cfg = c; get_tree().root.add_child(ld); await _fade(0.0); await get_tree().process_frame; await get_tree().process_frame; if not await ld.preload_match(c): ld.queue_free(); busy = false; Online.notice.emit("Could not load the map: " + Packs.err); goto_menu(); return
	if c.has("join"):
		var w: Dictionary = await Online.enter_match(c.join); if w.is_empty(): ld.queue_free(); busy = false; goto_menu(); return
		c.merge(w, true)
	var m := Match.new(); m.name = "Match"; match_ = m; get_tree().root.add_child(m); get_tree().current_scene = m; m.setup(c)
	if c.has("net"): m.net = c.net; c.net.attach(m)
	else: _offline(m, c)
	m.finished.connect(_finished)
	if not DisplayServer.get_name() == "headless": var pc := PlayerCtl.new(); m.add_child(pc); pc.setup(m); m.player = pc; m.reserve()
	await get_tree().process_frame; await get_tree().process_frame; if is_instance_valid(ld): await ld.done()
	busy = false
func _offline(m: Match, c: Dictionary) -> void:
	var info: Dictionary = DB.MODES[c.mode]; var names := DB.BOT_NAMES.duplicate(); names.shuffle(); var n: int = info.size; var my := 0 if not args.has("soak") else -1; var ops_a := ["vanguard", "spectre", "recon"]; var ops_b := ["crimson", "warlord"]
	if my == 0: m.add_pawn({"team": my, "name": Profile.d.name, "local": true, "op": Profile.d.op, "loadout": Profile.loadout()})
	if c.mode == "range":
		for i in 6: m.add_pawn({"team": 1, "name": "TARGET %d" % (i + 1), "bot": true, "op": "crimson", "diff": "recruit"})
	elif info.teams == 2:
		for t in 2: for i in (n - 1 if t == my else n): m.add_pawn({"team": t, "name": names.pop_back(), "bot": true, "op": (ops_a if t == 0 else ops_b)[randi() % (3 if t == 0 else 2)], "diff": c.get("diff", "regular")})
	else: for i in n - 1: m.add_pawn({"team": i + 1, "name": names.pop_back() if names.size() else "Bot %d" % i, "bot": true, "op": (ops_a + ops_b)[randi() % 5], "diff": c.get("diff", "regular")})
	if c.mode == "range": for b in m.bots.values(): b.idle = true
	if c.mode != "br": for p in m.pawns.values(): m.respawn.call_deferred(p)
func _finished(r: Dictionary) -> void: last_result = r
