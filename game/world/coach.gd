extends RefCounted
## First practice on the firing range: move, still targets, moving targets, then targets that shoot back.
## One short task at a time. Nothing is lost by missing or by being hit.
const STEPS := [["MOVE AND LOOK AROUND", 0], ["HIT 3 STILL TARGETS", 3], ["HIT 3 MOVING TARGETS", 3], ["NOW THEY SHOOT BACK", 3]]
const HELP_TOUCH := ["Left thumb moves, drag on the right side to look", "Hold the sight button to aim, then fire", "Follow the target and fire in short bursts", "Keep moving, you recover when nobody hits you"]
const HELP_KEYS := ["WASD moves, the mouse looks", "Right mouse button aims, left fires", "Follow the target and fire in short bursts", "Keep moving, you recover when nobody hits you"]
const GUN := {"primary": {"id": "raven", "att": {}, "camo": ""}, "secondary": {"id": "warden", "att": {}, "camo": ""}, "lethal": "frag", "tactical": "flash", "perks": []}
const SHOOTERS := 2         # how many targets fire at the same time
var m: Match; var step := -1; var got := 0; var seen_kills := 0; var walked := 0.0; var turned := 0.0; var last := Vector3.INF; var last_yaw := 0.0; var home := {}; var out_t := -1.0; var flash := 0.0

func setup(mm: Match) -> void: m = mm
func _begin() -> void:
	m.mode.info.teams = 2 # the targets are one team, or they would shoot each other
	for b in m.bots.values():
		var lo := GUN.duplicate(true); lo["op"] = b.p.op; b.lo_cache = [lo, lo]; b.hook = _drive
	m.player.hud.big_t = 0.0 # the first task instead of the title of the mode
	_next()
func _next() -> void:
	step += 1; got = 0; seen_kills = m.me.kills; flash = 1.0
	if step < STEPS.size(): return
	out_t = 0.0; m.player.hud.announce("READY FOR DUTY", "BACK TO THE LOBBY", UI.ACC, 3.4); Sfx.ui("ui/levelup")
func tick(dt: float) -> void:
	if m.me == null or m.player == null: return
	if step < 0: _begin()
	flash = maxf(0.0, flash - dt * 1.6)
	if out_t >= 0.0:
		var was := out_t; out_t += dt; if was < 3.0 and out_t >= 3.0: Game.goto_menu()
		return
	if not m.me.alive: last = Vector3.INF; return
	for g in m.me.guns: g.res = int(g.st.res) # nobody runs dry while learning
	m.me.streak = 0 # no kill streaks, they would only distract
	if step == 0:
		var g := m.me.global_position; if last != Vector3.INF: walked += minf(Vector2(g.x - last.x, g.z - last.z).length(), 0.5); turned += absf(wrapf(m.me.yaw - last_yaw, -PI, PI))
		last = g; last_yaw = m.me.yaw; if walked > 3.0 and turned > 0.9: _done()
		return
	if step == 3: m.me.hp = maxf(m.me.hp, 70.0)
	if m.me.kills != seen_kills: got += maxi(0, m.me.kills - seen_kills); seen_kills = m.me.kills; if got >= int(STEPS[step][1]): _done()
func _done() -> void: Sfx.ui("ui/capture"); _next()
## stands in for the brain of every target
func _drive(b: BotBrain, dt: float) -> void:
	var p := b.p; b.cmd.yaw = p.yaw; b.cmd.pitch = 0.0; if not p.alive: home.erase(p.id); return
	if not home.has(p.id): home[p.id] = {"at": p.global_position, "dir": 1.0 if p.id % 2 else -1.0, "t": 0.6 + 0.5 * (p.id % 4), "err": Vector2.ZERO, "stuck": 0.0}
	if step < 2 or step >= STEPS.size(): return
	var h: Dictionary = home[p.id]; var off: float = p.global_position.x - h.at.x; h.stuck = h.stuck + dt if absf(p.vel.x) < 0.2 else 0.0
	if absf(off) > 1.3 and signf(off) == h.dir or h.stuck > 0.5: h.dir = -h.dir; h.stuck = 0.0
	b.cmd.mx = 0.55 * h.dir * (1.0 if p.right().x >= 0.0 else -1.0)
	if step == 3 and _slot(p) < SHOOTERS and m.me.alive: _shoot(b, h, dt)
## place among the targets that are up, only the first ones fire
func _slot(p: Pawn) -> int:
	var n := 0; for q in m.bots.values(): if q.p.alive and q.p.id < p.id: n += 1
	return n
## slow, badly aimed bursts with long gaps
func _shoot(b: BotBrain, h: Dictionary, dt: float) -> void:
	var p := b.p; var o := p.eye_pos(); var c := m.me.global_position + Vector3(0, m.me.eye * 0.7, 0); var v := c - o; h.t = h.t - dt
	if h.t < -0.30: h.t = randf_range(1.6, 2.6); h.err = Vector2(randf_range(-4.0, 4.0), randf_range(-2.0, 2.5))
	b.cmd.yaw = atan2(-v.x, -v.z) + deg_to_rad(h.err.x); b.cmd.pitch = atan2(v.y, Vector2(v.x, v.z).length()) + deg_to_rad(h.err.y)
	if int(p.gun().get("mag", 1)) <= 0: b.cmd.b |= Cmd.RELOAD
	elif h.t < 0.0 and m.los(o, c, true): b.cmd.b |= Cmd.FIRE
func draw(h: Hud) -> void:
	if step < 0 or step >= STEPS.size(): return
	var w := 560.0; var r := Rect2(h.size.x * 0.5 - w * 0.5, 18, w, 86); UI.panel(h, r, Color(0.04, 0.047, 0.055, 0.82), 10, UI.LINE.lerp(UI.ACC, flash))
	UI.text(h, "%d / %d" % [step + 1, STEPS.size()], r.position + Vector2(22, 37), 20, UI.ACC, "cb", 0, false); UI.text(h, STEPS[step][0], Vector2(r.get_center().x, r.position.y + 39), 30, UI.TXT, "cb", 1, false)
	UI.text(h, (HELP_TOUCH if Settings.touch else HELP_KEYS)[step], Vector2(r.get_center().x, r.position.y + 68), 20, UI.DIM, "b", 1, false); var n: int = STEPS[step][1]
	for i in n: h.draw_circle(Vector2(r.end.x - 24 - (n - 1 - i) * 20, r.position.y + 30), 6.0, UI.ACC if i < got else Color(1, 1, 1, 0.18))
