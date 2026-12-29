extends Node
## Player account: level, currencies, weapon mastery, loadouts, challenges, battle pass, ranked and history. Saved locally with a checksum; synced to the server when online.
signal changed
signal rewarded(list: Array)
const SALT := "iv-7c1e"
var d := {}
func _ready() -> void: load_()
func fresh() -> Dictionary:
	return {"v": 1, "name": "Operator%d" % (randi() % 9000 + 1000), "uid": _hex(8), "key": _hex(16), "level": 1, "xp": 0, "prestige": 0, "credits": 1500, "gold": 200, "op": "vanguard", "ops": ["vanguard", "crimson"], "card": 0, "wpn": {}, "camos": {}, "owned": [], "loadouts": default_loadouts(), "sel": 0, "stats": {"kills": 0, "deaths": 0, "assists": 0, "wins": 0, "losses": 0, "matches": 0, "heads": 0, "shots": 0, "hits": 0, "best": 0, "time": 0.0, "caps": 0, "score": 0, "br_wins": 0}, "history": [], "rank": 0, "peak": 0, "pass_xp": 0, "pass_claim": [], "premium": false, "daily": {"day": 0, "list": []}, "weekly": {"week": 0, "list": []}, "ach": {}, "season": 1, "login": 0, "streak_days": 0, "play": {"queue": "quick", "mode": "tdm", "map": "auto", "diff": "regular"}, "boost": 0, "claimed_day": 0, "rank_got": 0}
func _hex(n: int) -> String: return Crypto.new().generate_random_bytes(n).hex_encode()
func key() -> String:
	if not d.has("key") or String(d.key) == "": d["key"] = _hex(16); save()
	return d.key
func default_loadouts() -> Array:
	var L := func(n: String, p: String, a: Dictionary, s: String, l: String, t: String, k: Array) -> Dictionary: return {"name": n, "primary": {"id": p, "att": a, "camo": ""}, "secondary": {"id": s, "att": {}, "camo": ""}, "lethal": l, "tactical": t, "perks": k, "streaks": ["uav", "strike", "sentry"]}
	return [L.call("ASSAULT", "raven", {}, "warden", "frag", "flash", ["lightweight", "ghost", "deadsilence"]), L.call("RUSH", "viper", {}, "warden", "frag", "flash", ["lightweight", "ghost", "deadsilence"]), L.call("BREACH", "breacher", {}, "warden", "frag", "flash", ["lightweight", "ghost", "deadsilence"]), L.call("CUSTOM 1", "raven", {}, "warden", "frag", "flash", ["lightweight", "ghost", "deadsilence"]), L.call("CUSTOM 2", "viper", {}, "warden", "frag", "flash", ["lightweight", "ghost", "deadsilence"])]
func load_() -> void:
	d = fresh(); if FileAccess.file_exists("user://profile.dat"):
		var t := FileAccess.get_file_as_string("user://profile.dat"); var i := t.find("\n"); if i > 0 and (SALT + t.substr(i + 1)).sha256_text() == t.substr(0, i): var q: Variant = JSON.parse_string(t.substr(i + 1)); if q is Dictionary: _merge(d, q)
	_ints(); if not DB.MODES.has(d.play.mode): d.play.mode = "tdm"
	if d.play.map != "auto" and not DB.MAPS.has(d.play.map): d.play.map = "auto"
	d.history = d.history.filter(func(h: Dictionary) -> bool: return DB.MODES.has(h.mode)); for L in [d.daily, d.weekly]: if L.list.any(func(c: Dictionary) -> bool: return c.k == "mode" and not DB.MODES.has(c.a)): L["day"] = 0; L["week"] = 0
	roll_challenges()
func _merge(a: Dictionary, b: Dictionary) -> void:
	for k in b:
		if k == "stats" and a.has(k) and b[k] is Dictionary: _merge(a[k], b[k])
		else: a[k] = b[k]
func _ints() -> void: for k in ["level", "xp", "credits", "gold", "rank", "peak", "pass_xp", "sel", "prestige", "boost", "rank_got"]: d[k] = int(d[k])
func save() -> void: var t := JSON.stringify(d); var f := FileAccess.open("user://profile.dat", FileAccess.WRITE); if f: f.store_string((SALT + t).sha256_text() + "\n" + t); changed.emit()
# ---- weapons
func w(id: String) -> Dictionary:
	if not d.wpn.has(id): d.wpn[id] = {"lv": 1, "xp": 0, "kills": 0, "heads": 0}
	return d.wpn[id]
func wlevel(id: String) -> int: return int(w(id).lv)
func has_weapon(id: String) -> bool: return d.level >= int(DB.W[id].lv) or id in d.owned
func has_att(wid: String, a: String) -> bool: return a == "none" or wlevel(wid) >= int(DB.A[a].lv) or a == "o_scope"
func has_camo(wid: String, c: String) -> bool: return c == "" or wlevel(wid) >= int(DB.CAMO[c][1]) or (wid + ":" + c) in d.owned or ("*:" + c) in d.owned
func unlocked(table: Dictionary, id: String) -> bool: return d.level >= int(table[id].get("lv", 1))
func loadout(i := -1) -> Dictionary: var l: Dictionary = (d.loadouts[int(d.sel) if i < 0 else i] as Dictionary).duplicate(true); l["op"] = d.op; return l
# ---- progression
func rank_info(r := -1) -> Dictionary:
	var x: int = int(d.rank) if r < 0 else r; var steps := [0, 300, 700, 1200, 1800, 2500, 3300, 4500]; var t := 0; for i in steps.size(): if x >= steps[i]: t = i
	var hi: int = steps[t + 1] if t < 7 else 99999; var div := clampi(4 - int(float(x - steps[t]) / maxf(1.0, (hi - steps[t]) / 4.0)), 1, 4) if t < 7 else 0; return {"tier": t, "name": DB.RANKS[t], "div": div, "lo": steps[t], "hi": hi, "pts": x}
func roll_challenges() -> void:
	var now: float = Time.get_unix_time_from_system() + float(Time.get_time_zone_from_system().bias) * 60.0; var day := int(now / 86400.0); var wk := int((now / 86400.0 + 3) / 7.0); var r := RandomNumberGenerator.new()
	if int(d.daily.day) != day: r.seed = day * 31 + 7; d.daily = {"day": day, "list": _pick(r, DAILY, 3)}; d.streak_days = int(d.streak_days) + 1 if int(d.login) == day - 1 else 1; d.login = day
	if int(d.weekly.week) != wk: r.seed = wk * 97 + 3; d.weekly = {"week": wk, "list": _pick(r, WEEKLY, 5)}
func _pick(r: RandomNumberGenerator, src: Array, n: int) -> Array:
	var p := range(src.size())
	var o: Array = []
	for i in n: var k := r.randi() % p.size(); var c: Array = src[p[k]]; p.remove_at(k); o.append({"k": c[0], "a": c[1], "n": c[2], "t": c[3], "xp": c[4], "cr": c[5], "p": 0, "done": false})
	return o
const DAILY := [["kills", "", 15, "Get 15 eliminations", 1200, 150], ["heads", "", 5, "Get 5 headshot eliminations", 1500, 180], ["matches", "", 3, "Complete 3 matches", 1000, 120], ["class", "SMG", 10, "10 eliminations with submachine guns", 1300, 160], ["class", "AR", 12, "12 eliminations with assault rifles", 1300, 160], ["class", "SG", 6, "6 eliminations with shotguns", 1400, 170], ["class", "PST", 5, "5 eliminations with pistols", 1500, 180], ["caps", "", 4, "Capture or hold 4 objectives", 1400, 170], ["wins", "", 2, "Win 2 matches", 1500, 200], ["assists", "", 8, "Earn 8 assists", 1100, 130], ["nades", "", 3, "3 eliminations with explosives", 1400, 170], ["class", "LMG", 8, "8 eliminations with machine guns", 1300, 160]]
const WEEKLY := [["kills", "", 120, "Get 120 eliminations", 6000, 900], ["heads", "", 35, "Get 35 headshot eliminations", 7000, 1000], ["wins", "", 10, "Win 10 matches", 8000, 1200], ["mode", "dom", 5, "Complete 5 Domination matches", 5000, 700], ["mode", "hp", 5, "Complete 5 Hardpoint matches", 5000, 700], ["mode", "snd", 4, "Complete 4 Search and Destroy matches", 6000, 900], ["mode", "ffa", 4, "Complete 4 Free For All matches", 6000, 850], ["class", "SR", 25, "25 eliminations with sniper rifles", 6500, 900], ["class", "DMR", 25, "25 eliminations with marksman rifles", 6000, 850], ["streak", "", 5, "Reach a 5 kill streak 5 times", 6500, 900], ["caps", "", 30, "Capture or hold 30 objectives", 6000, 850], ["melee", "", 10, "10 melee eliminations", 6000, 850]]
const ACH := {"first": ["First Contact", "Get your first elimination", "kills", 1, 20], "k100": ["Centurion", "100 eliminations", "kills", 100, 50], "k1000": ["War Machine", "1,000 eliminations", "kills", 1000, 200], "h50": ["Surgeon", "50 headshots", "heads", 50, 60], "h500": ["Mind Reader", "500 headshots", "heads", 500, 200], "w1": ["Winner", "Win a match", "wins", 1, 20], "w50": ["Unbroken", "Win 50 matches", "wins", 50, 150], "m25": ["Regular", "Play 25 matches", "matches", 25, 50], "s8": ["Rampage", "Reach an 8 kill streak", "best", 8, 80], "s15": ["Untouchable", "Reach a 15 kill streak", "best", 15, 200], "c50": ["Flag Bearer", "50 objective actions", "caps", 50, 80]}
func bump(k: String, a: String, n: int, out: Array) -> void:
	for L in [d.daily.list, d.weekly.list]:
		for c in L:
			if c.done or c.k != k or (c.a != "" and c.a != a): continue
			c.p = mini(int(c.p) + n, int(c.n)); if int(c.p) >= int(c.n): c.done = true; d.credits += int(c.cr); out.append({"t": "challenge", "n": c.t, "xp": c.xp, "cr": c.cr}); add_xp(int(c.xp), out)
func add_xp(n: int, out: Array) -> void:
	d.xp += n; d.pass_xp += n; while d.level < 150 and d.xp >= DB.xp_for(d.level):
		d.xp -= DB.xp_for(d.level); d.level += 1; var cr: int = 100 + int(d.level) * 10; d.credits += cr; var u: Array = []; for id in DB.W: if int(DB.W[id].lv) == d.level: u.append(DB.W[id].n)
		for T in [DB.EQUIP, DB.PERKS]: for id in T: if int(T[id].lv) == d.level: u.append(T[id].n)
		out.append({"t": "level", "n": d.level, "cr": cr, "u": u})
func add_wxp(id: String, n: int, out: Array) -> void:
	if not DB.W.has(id): return
	var q := w(id); q.xp = int(q.xp) + n; while int(q.lv) < 40 and int(q.xp) >= DB.wxp_for(int(q.lv)):
		q.xp = int(q.xp) - DB.wxp_for(int(q.lv)); q.lv = int(q.lv) + 1; var u: Array = []; for a in DB.A: if DB.A[a].get("lv", 0) == q.lv and DB.W[id].c in DB.A[a].get("for", []): u.append(DB.A[a].n)
		for c in DB.CAMO: if DB.CAMO[c][1] == q.lv: u.append(DB.CAMO[c][0] + " camo")
		out.append({"t": "wpn", "id": id, "n": q.lv, "u": u})
func pass_level() -> int: return mini(50, int(d.pass_xp / 2400.0) + 1)
## r: kills deaths assists score win mode map wk {id: [kills, heads]} streak caps melee nades time ranked diff
func commit(r: Dictionary) -> Dictionary:
	var out: Array = []; var s: Dictionary = d.stats; for k in ["kills", "deaths", "assists", "heads", "caps", "score", "shots", "hits"]: s[k] = int(s.get(k, 0)) + int(r.get(k, 0))
	s.matches = int(s.matches) + 1; s.best = maxi(int(s.best), int(r.get("streak", 0))); s.time = float(s.time) + float(r.get("time", 0.0))
	if r.win:
		s.wins = int(s.wins) + 1
		if r.mode == "br": s.br_wins = int(s.get("br_wins", 0)) + 1
	elif not r.get("draw", false): s.losses = int(s.losses) + 1
	var xp := int(r.score) + 300 + (500 if r.win else 0) + int(float(r.get("time", 0.0)) * 0.8); var cr := 40 + int(r.kills) * 6 + (60 if r.win else 0); d.credits += cr; var boosted: bool = int(d.boost) > 0; if boosted: d.boost = int(d.boost) - 1; xp *= 2
	var before := {"level": d.level, "xp": d.xp, "rank": d.rank}; add_xp(xp, out)
	for id in r.get("wk", {}): var q: Array = r.wk[id]; if DB.W.has(id): var g := w(id); g.kills = int(g.kills) + int(q[0]); g.heads = int(g.heads) + int(q[1]); add_wxp(id, int(q[0]) * 110 + int(q[1]) * 60 + 60, out); bump("class", DB.W[id].c, int(q[0]), out)
	bump("kills", "", int(r.kills), out); bump("heads", "", int(r.get("heads", 0)), out); bump("assists", "", int(r.assists), out); bump("matches", "", 1, out); bump("mode", r.mode, 1, out); bump("caps", "", int(r.get("caps", 0)), out); bump("melee", "", int(r.get("melee", 0)), out); bump("nades", "", int(r.get("nades", 0)), out); if r.win: bump("wins", "", 1, out)
	if int(r.get("streak", 0)) >= 5: bump("streak", "", 1, out)
	var dr := 0; if r.get("ranked", false) and not r.get("online", false): dr = (28 if r.win else -18) + clampi(int(r.kills) - int(r.deaths), -8, 12) + int(r.get("caps", 0)); if rank_info().tier < 2: dr = maxi(dr, -6)
	if r.get("ranked", false) and not r.get("online", false): dr = set_rank(int(d.rank) + dr, out)
	for a in ACH: if not d.ach.has(a) and int(s.get(ACH[a][2], 0)) >= int(ACH[a][3]): d.ach[a] = int(Time.get_unix_time_from_system()); d.gold += int(ACH[a][4]); out.append({"t": "ach", "n": ACH[a][0], "g": ACH[a][4]})
	d.history.push_front({"mode": r.mode, "map": r.map, "win": r.win, "draw": r.get("draw", false), "k": r.kills, "d": r.deaths, "a": r.assists, "score": r.score, "at": int(Time.get_unix_time_from_system()), "rk": dr}); if d.history.size() > 30: d.history.resize(30)
	save(); return {"xp": xp, "cr": cr, "list": out, "before": before, "rank": dr, "boost": boosted, "wait": r.get("ranked", false) and r.get("online", false)}
## new rank points, from this device in offline ranked or from the service online. pays each tier once and returns the change
func set_rank(n: int, out: Array) -> int:
	var was := int(d.rank); d.rank = maxi(0, n); d.peak = maxi(int(d.peak), int(d.rank)); var top: int = rank_info(int(d.peak)).tier
	while int(d.rank_got) <= top:
		var i := int(d.rank_got); var w: Dictionary = DB.RANK_REWARD[i]; d.rank_got = i + 1; d.credits += int(w.get("cr", 0)); d.gold += int(w.get("gold", 0))
		if w.has("camo"): d.owned.append("*:" + String(w.camo))
		out.append({"t": "rank", "n": DB.RANKS[i], "s": DB.reward_text(w)})
	return int(d.rank) - was
func buy(price: int, cur: String, item: String) -> bool:
	if int(d[cur]) < price: return false
	d[cur] = int(d[cur]) - price
	if item.begins_with("op:"): d.ops.append(item.substr(3))
	elif item == "premium": d.premium = true
	else: d.owned.append(item)
	save(); return true
