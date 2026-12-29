class_name DB
extends RefCounted
## Static game data: weapons, attachments, equipment, modes, maps, progression tables.

# dmg, hs: headshot x, range: [full until m, min dmg at m, min dmg], rpm, mag, res: reserve, rl/rle: tactical and empty reload s, ads: s, mv: move x, hip/adsp: spread deg,
# rv/rh: recoil per shot deg (vertical, horizontal), rc: recovery, pat: horizontal pattern, pen: wall penetration m, vel: muzzle velocity, modes
const W := {
	"raven": {"n": "MR-4 RAVEN", "c": "AR", "lv": 1, "dmg": 27, "hs": 1.5, "range": [24, 52, 18], "rpm": 780, "mag": 30, "res": 150, "rl": 1.95, "rle": 2.45, "ads": 0.23, "mv": 0.96, "hip": 2.3, "adsp": 0.10, "rv": 0.50, "rh": 0.20, "rc": 7.0, "pat": [0.0, 0.2, 0.5, 0.3, -0.4, -0.8, -0.6, 0.1, 0.7, 0.9, 0.4, -0.3], "pen": 0.35, "vel": 860, "modes": ["auto", "semi"], "anim": "ar", "tail": "rifle", "d": "Balanced carbine. Controllable, fast handling, dependable at any range."},
	"volk": {"n": "AKR-12 VOLK", "c": "AR", "lv": 4, "dmg": 34, "hs": 1.45, "range": [28, 58, 23], "rpm": 620, "mag": 30, "res": 120, "rl": 2.25, "rle": 2.85, "ads": 0.27, "mv": 0.94, "hip": 2.7, "adsp": 0.14, "rv": 0.74, "rh": 0.34, "rc": 6.2, "pat": [0.2, 0.6, 0.9, 0.5, -0.2, -0.9, -1.0, -0.4, 0.5, 1.0, 0.8, 0.0], "pen": 0.55, "vel": 720, "modes": ["auto", "semi"], "anim": "ak", "tail": "rifle", "d": "Heavy hitting rifle with punishing recoil. Three shots end most fights."},
	"talon": {"n": "SCR-H TALON", "c": "AR", "lv": 14, "dmg": 38, "hs": 1.4, "range": [32, 64, 27], "rpm": 540, "mag": 20, "res": 120, "rl": 2.1, "rle": 2.7, "ads": 0.28, "mv": 0.93, "hip": 2.8, "adsp": 0.09, "rv": 0.82, "rh": 0.24, "rc": 6.4, "pat": [0.0, -0.3, -0.6, -0.2, 0.4, 0.8, 0.5, 0.0], "pen": 0.6, "vel": 820, "modes": ["auto", "semi"], "anim": "ar", "tail": "heavy", "d": "Battle rifle. Slow, precise and brutal through light cover."},
	"kestrel": {"n": "BP-5 KESTREL", "c": "AR", "lv": 22, "dmg": 31, "hs": 1.45, "range": [30, 60, 21], "rpm": 950, "mag": 30, "res": 150, "rl": 2.3, "rle": 2.75, "ads": 0.25, "mv": 0.95, "hip": 2.4, "adsp": 0.07, "rv": 0.46, "rh": 0.16, "rc": 8.5, "pat": [0.0, 0.2, 0.1], "pen": 0.4, "vel": 900, "modes": ["burst", "semi"], "burst": 3, "burst_gap": 0.17, "anim": "bullpup", "tail": "rifle", "d": "Bullpup burst rifle. One clean burst to the chest settles it."},
	"viper": {"n": "MP-9 VIPER", "c": "SMG", "lv": 2, "dmg": 24, "hs": 1.4, "range": [13, 30, 14], "rpm": 860, "mag": 30, "res": 180, "rl": 1.7, "rle": 2.2, "ads": 0.18, "mv": 1.02, "hip": 1.7, "adsp": 0.18, "rv": 0.36, "rh": 0.20, "rc": 8.0, "pat": [0.1, 0.4, 0.2, -0.3, -0.5, 0.0, 0.4], "pen": 0.18, "vel": 400, "modes": ["auto", "semi"], "anim": "smg", "tail": "pistol", "d": "Smooth, quick and forgiving. The close quarters standard."},
	"wasp": {"n": "VX-45 WASP", "c": "SMG", "lv": 9, "dmg": 29, "hs": 1.35, "range": [12, 28, 17], "rpm": 690, "mag": 28, "res": 168, "rl": 1.8, "rle": 2.3, "ads": 0.20, "mv": 1.0, "hip": 1.8, "adsp": 0.17, "rv": 0.40, "rh": 0.15, "rc": 8.0, "pat": [0.0, -0.3, -0.2, 0.3, 0.5, 0.1], "pen": 0.2, "vel": 300, "modes": ["auto", "burst"], "burst": 2, "burst_gap": 0.12, "anim": "smg", "tail": "pistol", "d": "Large calibre submachine gun. Low recoil with real stopping power."},
	"hornet": {"n": "PDX-90 HORNET", "c": "SMG", "lv": 18, "dmg": 20, "hs": 1.4, "range": [15, 34, 13], "rpm": 960, "mag": 50, "res": 200, "rl": 2.4, "rle": 2.8, "ads": 0.21, "mv": 1.0, "hip": 1.9, "adsp": 0.20, "rv": 0.31, "rh": 0.24, "rc": 8.5, "pat": [0.2, 0.5, -0.1, -0.6, -0.3, 0.4, 0.6, 0.0], "pen": 0.3, "vel": 710, "modes": ["auto"], "anim": "topmag", "tail": "pistol", "d": "Fifty rounds in a compact shell. Holds a doorway all day."},
	"longbow": {"n": "LR-338 LONGBOW", "c": "SR", "lv": 6, "dmg": 118, "hs": 2.0, "range": [90, 200, 96], "rpm": 44, "mag": 5, "res": 30, "rl": 2.9, "rle": 3.6, "ads": 0.42, "mv": 0.88, "hip": 6.0, "adsp": 0.0, "rv": 4.2, "rh": 0.6, "rc": 3.4, "pat": [0.3, -0.3], "pen": 1.0, "vel": 930, "modes": ["bolt"], "anim": "bolt", "tail": "heavy", "optic": "o_scope", "d": "Magnum bolt action. One round, chest or above."},
	"huntsman": {"n": "M91 HUNTSMAN", "c": "SR", "lv": 26, "dmg": 104, "hs": 2.0, "range": [70, 160, 84], "rpm": 56, "mag": 5, "res": 30, "rl": 2.7, "rle": 3.3, "ads": 0.36, "mv": 0.92, "hip": 5.4, "adsp": 0.0, "rv": 3.8, "rh": 0.7, "rc": 3.8, "pat": [0.2, -0.4], "pen": 0.9, "vel": 860, "modes": ["bolt"], "anim": "bolt", "tail": "heavy", "optic": "o_marksman", "d": "Old steel and walnut. Faster on target than any modern rival."},
	"sentinel": {"n": "SR-25 SENTINEL", "c": "DMR", "lv": 11, "dmg": 52, "hs": 1.9, "range": [48, 100, 42], "rpm": 300, "mag": 15, "res": 90, "rl": 2.1, "rle": 2.6, "ads": 0.30, "mv": 0.93, "hip": 3.4, "adsp": 0.02, "rv": 1.25, "rh": 0.28, "rc": 5.6, "pat": [0.2, -0.4, 0.3, -0.2], "pen": 0.7, "vel": 850, "modes": ["semi"], "anim": "ar", "tail": "heavy", "optic": "o_acog", "d": "Two shots from anywhere on the map. Rewards rhythm."},
	"strelok": {"n": "SVK STRELOK", "c": "DMR", "lv": 28, "dmg": 62, "hs": 1.8, "range": [55, 120, 50], "rpm": 210, "mag": 10, "res": 80, "rl": 2.3, "rle": 2.9, "ads": 0.33, "mv": 0.92, "hip": 3.8, "adsp": 0.02, "rv": 1.75, "rh": 0.45, "rc": 5.0, "pat": [0.4, -0.3, 0.6, -0.6], "pen": 0.8, "vel": 830, "modes": ["semi"], "anim": "ak", "tail": "heavy", "optic": "o_marksman", "d": "Full power marksman rifle. Slow cadence, long reach."},
	"breacher": {"n": "M8 BREACHER", "c": "SG", "lv": 3, "dmg": 17, "pellets": 9, "hs": 1.2, "range": [7, 17, 5], "rpm": 72, "mag": 7, "res": 42, "rl": 0.46, "rle": 0.46, "ads": 0.24, "mv": 0.98, "hip": 3.0, "adsp": 2.2, "rv": 2.6, "rh": 0.5, "rc": 5.0, "pat": [0.3, -0.3], "pen": 0.1, "vel": 400, "modes": ["pump"], "anim": "pump", "tail": "shotgun", "d": "Pump action. Inside a room nothing argues with it."},
	"hammer": {"n": "AS-12 HAMMER", "c": "SG", "lv": 24, "dmg": 12, "pellets": 8, "hs": 1.15, "range": [6, 15, 4], "rpm": 260, "mag": 16, "res": 64, "rl": 2.8, "rle": 3.4, "ads": 0.27, "mv": 0.94, "hip": 3.6, "adsp": 2.8, "rv": 1.7, "rh": 0.6, "rc": 5.4, "pat": [0.4, -0.5, 0.6, -0.3], "pen": 0.1, "vel": 400, "modes": ["auto"], "anim": "drum", "tail": "shotgun", "d": "Drum fed automatic shotgun. Loud, wild and convincing."},
	"rampart": {"n": "MG-5 RAMPART", "c": "LMG", "lv": 8, "dmg": 29, "hs": 1.4, "range": [34, 70, 22], "rpm": 740, "mag": 100, "res": 200, "rl": 4.4, "rle": 5.2, "ads": 0.40, "mv": 0.85, "hip": 3.6, "adsp": 0.17, "rv": 0.56, "rh": 0.36, "rc": 5.6, "pat": [0.3, 0.6, 0.2, -0.5, -0.8, -0.1, 0.6], "pen": 0.6, "vel": 880, "modes": ["auto"], "anim": "belt", "tail": "rifle", "d": "Belt fed. A hundred rounds of suppression, best fired prone."},
	"bulwark": {"n": "RK-74 BULWARK", "c": "LMG", "lv": 20, "dmg": 33, "hs": 1.4, "range": [34, 72, 25], "rpm": 610, "mag": 75, "res": 225, "rl": 3.4, "rle": 4.0, "ads": 0.35, "mv": 0.88, "hip": 3.3, "adsp": 0.15, "rv": 0.62, "rh": 0.30, "rc": 5.8, "pat": [0.2, 0.5, 0.7, 0.0, -0.6, -0.7, 0.1], "pen": 0.6, "vel": 745, "modes": ["auto", "semi"], "anim": "drumak", "tail": "rifle", "d": "Drum fed squad weapon. Rifle handling, machine gun stamina."},
	"warden": {"n": "P19 WARDEN", "c": "PST", "lv": 1, "dmg": 28, "hs": 1.5, "range": [14, 32, 17], "rpm": 430, "mag": 15, "res": 60, "rl": 1.45, "rle": 1.8, "ads": 0.14, "mv": 1.06, "hip": 1.6, "adsp": 0.20, "rv": 0.95, "rh": 0.28, "rc": 8.0, "pat": [0.2, -0.3, 0.3], "pen": 0.15, "vel": 370, "modes": ["semi"], "anim": "pistol", "tail": "pistol", "d": "Service sidearm. Faster than reloading."},
	"stinger": {"n": "MP-18 STINGER", "c": "PST", "lv": 12, "dmg": 19, "hs": 1.35, "range": [10, 24, 11], "rpm": 1050, "mag": 20, "res": 80, "rl": 1.6, "rle": 1.95, "ads": 0.16, "mv": 1.05, "hip": 2.4, "adsp": 0.5, "rv": 0.62, "rh": 0.42, "rc": 8.0, "pat": [0.4, -0.5, 0.7, -0.7, 0.2], "pen": 0.12, "vel": 370, "modes": ["auto", "semi"], "anim": "pistol", "tail": "pistol", "d": "Machine pistol with a compensator. Empties before you blink."},
	"judge": {"n": "DE-50 JUDGE", "c": "PST", "lv": 16, "dmg": 55, "hs": 1.8, "range": [18, 40, 34], "rpm": 190, "mag": 7, "res": 35, "rl": 1.7, "rle": 2.1, "ads": 0.19, "mv": 1.02, "hip": 2.2, "adsp": 0.10, "rv": 2.9, "rh": 0.6, "rc": 5.2, "pat": [0.3, -0.4, 0.5], "pen": 0.4, "vel": 470, "modes": ["semi"], "anim": "pistol", "tail": "heavy", "d": "Hand cannon. Two hits, or one between the eyes."},
}
const CLASSES := {"AR": "Assault Rifles", "SMG": "Submachine Guns", "SR": "Sniper Rifles", "DMR": "Marksman Rifles", "SG": "Shotguns", "LMG": "Light Machine Guns", "PST": "Pistols"}
const MELEE := {"dmg": 100, "reach": 2.1, "time": 0.62, "hit": 0.18}

# attachments: slot, classes, stat multipliers
const A := {
	"none": {"n": "None", "slot": ""},
	"o_reddot": {"n": "Micro Dot", "slot": "optic", "for": ["AR", "SMG", "SG", "LMG", "DMR", "PST"], "lv": 2, "fx": {"ads": 1.02}, "d": "Clean 1x red dot"},
	"o_holo": {"n": "Holo Sight", "slot": "optic", "for": ["AR", "SMG", "SG", "LMG", "DMR"], "lv": 5, "fx": {"ads": 1.04}, "d": "Wide holographic window"},
	"o_acog": {"n": "Prism 3.4x", "slot": "optic", "for": ["AR", "SMG", "LMG", "DMR", "SR"], "lv": 8, "fx": {"ads": 1.10, "rv": 0.96}, "d": "Fixed magnification prism scope"},
	"o_marksman": {"n": "Marksman 4.6x", "slot": "optic", "for": ["DMR", "SR", "AR", "LMG"], "lv": 12, "fx": {"ads": 1.16}, "d": "Compact scope for medium range"},
	"o_scope": {"n": "Longshot 7x", "slot": "optic", "for": ["SR", "DMR"], "lv": 1, "fx": {"ads": 1.0}, "d": "Long range scope with steady hold"},
	"m_suppressor": {"n": "Suppressor", "slot": "muzzle", "for": ["AR", "SMG", "SR", "DMR", "PST", "LMG"], "lv": 4, "fx": {"range": 0.88, "ads": 1.06}, "d": "Hides you from the radar when firing"},
	"m_comp": {"n": "Compensator", "slot": "muzzle", "for": ["AR", "SMG", "LMG", "DMR", "SG", "SR"], "lv": 7, "fx": {"rv": 0.84, "rh": 0.88, "ads": 1.05}, "d": "Vents gas upward to tame climb"},
	"g_vert": {"n": "Vertical Grip", "slot": "under", "for": ["AR", "SMG", "LMG", "DMR"], "lv": 3, "fx": {"rh": 0.76, "mv": 0.99}, "d": "Reduces side to side recoil"},
	"g_angled": {"n": "Angled Grip", "slot": "under", "for": ["AR", "SMG", "LMG", "DMR"], "lv": 9, "fx": {"ads": 0.88}, "d": "Brings sights up faster"},
	"l_laser": {"n": "Tac Laser", "slot": "side", "for": ["AR", "SMG", "SG", "LMG", "PST", "DMR"], "lv": 6, "fx": {"hip": 0.70}, "d": "Tightens hip fire. Visible to enemies"},
	"mag_ext": {"n": "Extended Mag", "slot": "mag", "for": ["AR", "SMG", "LMG", "DMR", "PST", "SG", "SR"], "lv": 10, "fx": {"mag": 1.4, "rl": 1.12, "mv": 0.985}, "d": "More rounds, slower reload"},
	"mag_fast": {"n": "Fast Mag", "slot": "mag", "for": ["AR", "SMG", "LMG", "DMR", "PST", "SG", "SR"], "lv": 13, "fx": {"rl": 0.78}, "d": "Pull tabs for quicker reloads"},
	"s_light": {"n": "Light Stock", "slot": "stock", "for": ["AR", "SMG", "LMG", "DMR", "SR", "SG"], "lv": 11, "fx": {"mv": 1.035, "ads": 0.95, "rv": 1.06}, "d": "Mobility over stability"},
	"s_heavy": {"n": "Precision Stock", "slot": "stock", "for": ["AR", "SMG", "LMG", "DMR", "SR", "SG"], "lv": 15, "fx": {"rv": 0.90, "rh": 0.92, "ads": 1.05, "mv": 0.985}, "d": "Stability over mobility"},
}
const SLOTS := ["optic", "muzzle", "under", "side", "mag", "stock"]
const SLOT_NAMES := {"optic": "OPTIC", "muzzle": "MUZZLE", "under": "UNDERBARREL", "side": "LASER", "mag": "MAGAZINE", "stock": "STOCK"}
const CAMO := {"woodland": ["Woodland", 3], "desert": ["Dune", 5], "arctic": ["Arctic", 8], "digital": ["Digital", 11], "tiger": ["Tiger", 14], "bluetiger": ["Blue Tiger", 17], "carbon": ["Carbon", 20], "crimson": ["Crimson", 23], "magma": ["Magma", 26], "gold": ["Gold", 30], "platinum": ["Platinum", 35], "diamond": ["Diamond", 40]}

const EQUIP := {
	"frag": {"n": "Frag Grenade", "slot": "lethal", "lv": 1, "fuse": 3.2, "radius": 7.5, "dmg": 150, "count": 1, "d": "Cook it, bounce it, clear the room"},
	"charge_s": {"n": "Sticky Charge", "slot": "lethal", "lv": 10, "fuse": 2.2, "radius": 5.0, "dmg": 160, "count": 1, "stick": true, "d": "Sticks to walls, vehicles and people"},
	"knife": {"n": "Throwing Knife", "slot": "lethal", "lv": 15, "fuse": 0.0, "radius": 0.0, "dmg": 120, "count": 1, "d": "Silent and retrievable"},
	"flash": {"n": "Flashbang", "slot": "tactical", "lv": 1, "fuse": 1.8, "radius": 12.0, "dmg": 0, "count": 2, "d": "Blinds and deafens anyone looking"},
	"smoke": {"n": "Smoke Grenade", "slot": "tactical", "lv": 5, "fuse": 1.2, "radius": 5.5, "dmg": 0, "count": 1, "d": "Blocks sight lines for twelve seconds"},
	"stim": {"n": "Stim Shot", "slot": "tactical", "lv": 12, "fuse": 0.0, "radius": 0.0, "dmg": 0, "count": 1, "d": "Restores health at once"},
}
const PERKS := {
	"lightweight": {"n": "Lightweight", "slot": 0, "lv": 1, "d": "Move 6% faster and slide further"}, "scavenger": {"n": "Scavenger", "slot": 0, "lv": 6, "d": "Refill ammo from fallen enemies"}, "flak": {"n": "Flak Vest", "slot": 0, "lv": 13, "d": "Take 45% less explosive damage"},
	"ghost": {"n": "Ghost", "slot": 1, "lv": 1, "d": "Stay off enemy recon scans"}, "quickfix": {"n": "Quick Fix", "slot": 1, "lv": 7, "d": "Health recovers sooner, faster after kills"}, "toughness": {"n": "Toughness", "slot": 1, "lv": 17, "d": "Flinch 70% less when hit"},
	"deadsilence": {"n": "Dead Silence", "slot": 2, "lv": 1, "d": "Footsteps are much quieter"}, "fasthands": {"n": "Fast Hands", "slot": 2, "lv": 8, "d": "Swap weapons and throw equipment faster"}, "tracker": {"n": "Tracker", "slot": 2, "lv": 19, "d": "See where enemies walked in the last eight seconds"},
}
const STREAKS := {"uav": {"n": "Recon Drone", "kills": 4, "d": "Reveals enemies on the radar"}, "strike": {"n": "Precision Strike", "kills": 6, "d": "Artillery on a marked position"}, "sentry": {"n": "Overwatch Gunship", "kills": 9, "d": "Orbiting gunship engages enemies"}}

const MODES := {
	"tdm": {"n": "Team Deathmatch", "s": "TDM", "teams": 2, "size": 5, "limit": 50, "time": 600, "respawn": 3.0, "d": "First team to 50 eliminations wins"},
	"ffa": {"n": "Free For All", "s": "FFA", "teams": 0, "size": 8, "limit": 25, "time": 600, "respawn": 2.0, "d": "Every operator for themselves. First to 25"},
	"dom": {"n": "Domination", "s": "DOM", "teams": 2, "size": 5, "limit": 150, "time": 600, "respawn": 4.0, "d": "Capture and hold three flags"},
	"hp": {"n": "Hardpoint", "s": "HP", "teams": 2, "size": 5, "limit": 150, "time": 480, "respawn": 4.0, "d": "Hold the rotating hill"},
	"snd": {"n": "Search & Destroy", "s": "S&D", "teams": 2, "size": 5, "limit": 5, "time": 120, "respawn": 0.0, "d": "Plant or defuse. One life per round"},
	"range": {"n": "Firing Range", "s": "RANGE", "teams": 0, "size": 1, "limit": 0, "time": 0, "respawn": 1.0, "d": "Test any weapon on live targets"},
}
const MAPS := {
	"kasir": {"n": "KASIR OUTPOST", "e": "Desert military base", "d": "Hangar, command post and comms roof ringed by HESCO walls", "size": "MEDIUM"},
	"meridian": {"n": "MERIDIAN", "e": "Modern urban city", "d": "Dusk over a barricaded downtown block", "size": "MEDIUM"},
	"proving": {"n": "PROVING GROUND", "e": "Military training facility", "d": "Plywood kill house inside a live fire warehouse", "size": "SMALL"},
	"foundry": {"n": "FOUNDRY 9", "e": "Abandoned industrial complex", "d": "Golden light through a dead steelworks", "size": "MEDIUM"},
	"whiteout": {"n": "WHITEOUT", "e": "Snow covered installation", "d": "An arctic radar station cut off by the storm", "size": "MEDIUM"},
}
const MP_MAPS := ["kasir", "meridian", "proving", "foundry", "whiteout"]
const DIFF := { # reaction s, aim error deg, tracking speed, burst discipline, head chance, hearing m
	"recruit": {"n": "Recruit", "react": 0.72, "err": 4.6, "track": 3.4, "head": 0.05, "hear": 14.0, "nade": 0.10, "fov": 95.0},
	"regular": {"n": "Regular", "react": 0.46, "err": 3.0, "track": 5.2, "head": 0.12, "hear": 20.0, "nade": 0.25, "fov": 110.0},
	"hardened": {"n": "Hardened", "react": 0.30, "err": 2.0, "track": 7.5, "head": 0.22, "hear": 27.0, "nade": 0.45, "fov": 125.0},
	"veteran": {"n": "Veteran", "react": 0.19, "err": 1.25, "track": 11.0, "head": 0.34, "hear": 34.0, "nade": 0.65, "fov": 140.0},
}
const RANK_REWARD := [{"cr": 150}, {"cr": 400}, {"cr": 700, "camo": "digital"}, {"cr": 1000, "gold": 60}, {"cr": 1400, "gold": 100}, {"cr": 2000, "gold": 160}, {"cr": 3000, "gold": 240}, {"gold": 400, "camo": "diamond"}]
static func reward_text(r: Dictionary) -> String:
	var o := PackedStringArray()
	if r.has("cr"): o.append("%s credits" % UI.num(r.cr))
	if r.has("gold"): o.append("%d gold" % r.gold)
	if r.has("camo"): o.append("%s camo" % CAMO[r.camo][0])
	return ", ".join(o)
const RANKS := ["Recruit", "Bronze", "Silver", "Gold", "Platinum", "Diamond", "Master", "Iron Verdict"]
const BOT_NAMES := ["Reaper_47", "NoScope", "xVandal", "Kilo-6", "Maverick", "Sablefox", "Rook", "Dagger.ow", "Hexen", "Torque", "Bishop", "Ghostline", "Pyro", "Nomad_EU", "Juno", "Cinder", "Ibex", "Raptor", "Moxie", "Tundra", "Vex", "Onyx", "Kodiak", "Slate", "Echo-9", "Havoc", "Mirage", "Quill", "Brig", "Talos", "Wraith", "Zephyr", "Ember", "Lynx", "Saber", "Jackal", "Corsair", "Nyx", "Bolt", "Drifter", "Atlas", "Fable", "Grim", "Halo-7", "Iris", "Jinx", "Karma", "Loki", "Mako", "Nitro"]

static func xp_for(level: int) -> int: return 800 + (level - 1) * 260
static func wxp_for(level: int) -> int: return 300 + (level - 1) * 90

## final stats of a weapon with its attachments
static func stats(id: String, att: Dictionary) -> Dictionary:
	var s: Dictionary = W[id].duplicate(true); s["id"] = id; s["sup"] = false
	for slot in att:
		var a: Dictionary = A.get(att[slot], {}); var fx: Dictionary = a.get("fx", {})
		for k in fx:
			if k == "range": s.range = [s.range[0] * fx[k], s.range[1] * fx[k], s.range[2]]
			elif k == "mag": s.mag = int(ceil(s.mag * float(fx[k])))
			elif k == "rl": s.rl *= fx[k]; s.rle *= fx[k]
			else: s[k] = s[k] * float(fx[k])
		if att[slot] == "m_suppressor": s.sup = true
	s["optic_id"] = att.get("optic", s.get("optic", "")); s["zoom"] = {"o_reddot": 1.25, "o_holo": 1.35, "o_acog": 3.0, "o_marksman": 4.2, "o_scope": 6.4}.get(s.optic_id, 1.22); s["scoped"] = s.optic_id in ["o_marksman", "o_scope"]
	return s

## damage after range falloff
static func damage_at(s: Dictionary, dist: float) -> float:
	var r: Array = s.range
	if dist <= r[0]: return s.dmg
	if dist >= r[1]: return r[2]
	return lerpf(s.dmg, r[2], (dist - r[0]) / (r[1] - r[0]))

## 0..100 bars for the armory
static func bars(id: String, att: Dictionary) -> Dictionary:
	var s := stats(id, att); var p: float = s.get("pellets", 1); var d: float = s.dmg * (minf(p, 6.0))
	return {"DAMAGE": clampf(d / 1.1, 8, 100), "FIRE RATE": clampf(s.rpm / 10.5, 4, 100), "RANGE": clampf(s.range[0] * 0.9 + s.range[1] * 0.35, 5, 100), "ACCURACY": clampf(100 - s.adsp * 60 - s.hip * 4.5, 8, 100), "CONTROL": clampf(100 - s.rv * 34 - s.rh * 48, 6, 100), "HANDLING": clampf(150 - s.ads * 330, 5, 100), "MOBILITY": clampf((s.mv - 0.8) * 340, 5, 100)}
