# Iron Verdict

A first-person military shooter for phones, with the same build running in desktop browsers. Built with Godot 4.8.

- **Five maps**: Kasir Outpost (desert base), Meridian (city at dusk), Proving Ground (training facility), Foundry 9 (abandoned steelworks), Whiteout (arctic radar station)
- **Five modes**: Team Deathmatch, Free For All, Domination, Hardpoint, Search & Destroy, plus a firing range
- **18 weapons** in seven classes, 14 attachments, 12 finishes, equipment, perks and kill streaks
- **Online**: matchmaking with AI backfill, ranked, parties, friends, private rooms, team voice, leaderboards, authoritative servers. Offline, bots fill every match
- **Progression**: levels, weapon levels, 50 tier battle pass, daily and weekly orders, achievements, ranked rewards, match history. Everything is earned by playing, there are no purchases

This branch is the game's source. Branch `main` holds only the finished builds and the container that runs online.

## Folders

| Folder | What is in it |
|---|---|
| `game/` | The Godot project. Open `project.godot` in Godot 4.8 and press play |
| `server/` | Matchmaking service (Node 22) with tests, it also hands out the browser build |
| `tools/` | Everything that generates the art, maps, sound and release builds |
| `build/`, `host/` | Release output, not in the repository |
| `docs/` | [Running a server](docs/SERVER.md), [credits and licences](docs/CREDITS.md) |

## Building

```
python3 tools/release.py web      # browser build in build/web, serve it over http(s)
python3 tools/release.py apk      # Android arm64 package in build/apk
python3 tools/release.py server   # headless Linux game server in build/server
python3 tools/release.py host     # browser build and server for the online container, then tools/to_main.sh puts them online
```

A page that comes from the online container plays on that server by itself. For the Android app add `--server=wss://play.example.com`. Players can also type an address in Settings.

The APK is signed with a debug key so it installs directly. For a store release, set `IV_KEYSTORE`, `IV_KEY_ALIAS` and `IV_KEY_PASS` to your own key first.

The map textures in this repository are half the size they were painted at, which is what browsers and most phones use. `tools/maps/*.py` paints them again in full.

Requirements: Godot 4.8 with export templates, Python 3 with `opencv-python` and `fonttools`, and for Android a JDK 17+ plus `apksigner`.

### Art tools

Only needed to change maps, props, weapons or characters, the results are already in `game/`. They want Python with `numpy`, `scipy`, `opencv-python`, `meshoptimizer`, `xatlas` and Blender's `bpy` module, plus `g++` and Embree 4 for three small helpers that compile themselves on first use.

Scans and skies are fetched from Poly Haven the first time a tool needs them and kept in `.cache/`, which can be deleted. Animations, the soldier models, recorded sounds and the voice model have to be downloaded by hand; the tool that needs one says what to put where.

## Controls

| Action | Keyboard and mouse | Controller | Touch |
|---|---|---|---|
| Move, look | WASD, mouse | sticks | left stick, drag right side, gyro |
| Fire, aim | mouse buttons | triggers | fire (two buttons), sight |
| Jump, climb, vault, ladders | Space | A | jump |
| Sprint | Shift | L3 | push the stick up |
| Crouch, slide while sprinting | C | B | crouch |
| Prone | Z | D-pad down | prone |
| Reload, swap | R, Q | X, Y | reload, tap the weapon |
| Melee, lethal, tactical | V, G, 4 | R3, RB, LB | buttons |
| Fire mode, inspect | B, I | | |
| Plant, defuse | hold F | hold X | hold the hand |
| Kill streaks | 5, 6, 7 | D-pad up | icon on the right |
| Scoreboard, pause | Tab, Esc | Start | top right |
| Push to talk | Y | | microphone |

Every touch button can be moved, resized and faded in Settings → Customise touch layout.

## Speed on phones

A browser on an iPhone hands every graphics call to another process, so the number of calls decides the frame rate more than the size of the picture.

- `tools/web/glfast.js` sits in the page and drops calls that change nothing. `node tools/web/glcheck.js build/web "match=tdm&map=kasir"` plays a match, compares the state real draws see with what the engine asked for and prints calls per frame. A match should stay near 100 to 160 draws and below about 2,000 calls
- `game/ui/still.gd` paints parts of the display that seldom change into a texture. Put new static panels there, not in `hud.gd`
- `game/tools/build_map.gd` joins small pieces of a map, `--script res://tools/statlist.gd -- kasir` lists what is left
- `game/core/pace.gd` trades resolution and effects for a steady frame rate, `--script res://tools/pacetest.gd` runs it against made-up slow devices
- `python3 tools/web/webkit.py build/web out "match=tdm&map=kasir&touch&nopop" 25 5` plays the build in WebKit, the engine of every iPhone browser

## Who sees whom online

The server only sends the enemies a player can see, hear or find on the radar (`_visible` in `game/net/net_session.gd`), and the player's game hides the others. Both sides are easy to break without noticing, so measure after a change:

- `godot --headless --fixed-fps 60 --path game res://tools/vistest.tscn -- map=kasir mode=tdm secs=100` gives every bot the screen of a player and reports enemies in plain view who were not sent. They should stay below 0.3 % of the time and never be more than 0.2 s late
- Start a match server and a game with `trace=1`, keep both logs and run `godot --headless --path game res://tools/tracecheck.tscn -- server=<log> client=<log> map=<id>`. It compares what the player saw with where everybody really was. There should be no phantoms at all
- `godot --path game --fixed-fps 60 res://tools/bodytest.tscn -- map=proving out=<folder>` takes pictures of a soldier who falls and comes back, and counts the figures

## Changing things

- Weapon, attachment, equipment, mode and progression numbers are all in `game/core/db.gd`
- A map is one Python file in `tools/maps/`. `python3 tools/maps/kasir.py` rebuilds geometry and bakes its lighting; then run `godot --headless --path game --import` and `godot --headless --path game --script res://tools/build_map.gd -- kasir`
- After changing a map, `python3 tools/passages.py kasir > /tmp/p.json` followed by `godot --headless --path game --script res://tools/passcheck.gd -- /tmp/p.json` walks a player through every doorway and staircase, and `--script res://tools/navcheck.gd -- kasir` lists areas bots cannot reach. Doorways with a step up, such as the tram, are reported although they work. `tools/minimap.py` and `tools/menuart.py` refresh the minimap and menu pictures
- To add a scanned prop, list its Poly Haven name in `tools/props.py` and place it with `K.prop('name', (x, y, z), yaw)` in a map. Thin, boxy or wiry things look better as low poly stand-ins with the scan baked on: describe their shape in `tools/propbake.py`
- The soldiers come from Microsoft Rocketbox avatars: `tools/uniform.py` paints them, `python3 tools/avatar.py vanguard arms_vanguard` builds the soldier and his first person arms, `tools/build_actors.gd` brings them into the game. Run `tools/lite_bodies.gd` afterwards for the compact meshes used at a distance and for shadows
- After changing the shape of a weapon, run `game/tools/dump_guns.gd` and then `python3 tools/grips.py raven` so that both hands close around it again
- Command line switches for quick tests, after `--`: `match=tdm map=kasir diff=hardened`, `auto` lets a bot play for you, `gfx=0..3` forces a quality level
- `godot --headless --path game --fixed-fps 60 -- match=tdm map=kasir soak=play len=120` runs a bot match at full speed and reports stuck bots and balance; `soak=chaos` sends pawns climbing everywhere to find ways out of a map
