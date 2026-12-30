# Running Iron Verdict online

One Node process hands out the game page and handles accounts, friends, parties, queues, private rooms, ratings and leaderboards. For every match it starts one headless copy of the game, which simulates everything and only accepts players holding a signed ticket.

```
browser ──https──▶ service (Node, SQLite) ──spawns──▶ game server (one process per match)
        ──wss────▶ service ──/m/<port>──────────────▶┘
```

Everything runs in one container behind one address. Players open that address and are online, there is nothing to type in.

## Hosting it

Branch `main` of the repository holds exactly what a host needs: the `Dockerfile`, the service and the finished builds in `host/`. Any service that builds a Dockerfile from GitHub and allows WebSockets can run it.

On [Railway](https://railway.com):

1. Sign in with GitHub, choose **New Project**, then **Deploy from GitHub repo**, and pick this repository
2. When the build is done, open the service, then **Settings → Networking → Generate Domain**. That address is the game
3. Under **Settings → Regions** pick the one closest to your players
4. To keep accounts and rankings when you update, attach a **Volume** with the mount path `/data`

On a machine of your own with Docker, from the project folder: `DOMAIN=play.example.com docker compose -f server/docker-compose.yml up -d --build`. It fetches its own certificate.

Expect about 60 MB of memory for the service and 100 to 200 MB plus a tenth of a processor core per match. The service works out from the memory it is given how many matches it allows at once.

## Updating it

`python3 tools/release.py host` builds the game and the server and writes them to `host/`. Commit that to `main` and the host rebuilds by itself.

## Trying it without a host

```
cd server && npm install
GAME_CMD="godot --headless --path ../game" WEB_DIR=../build/web npm start      # then open http://localhost:8900
```

The Android app needs the address: **Settings → Server**, `wss://<your address>`, or build it in with `python3 tools/release.py apk --server=wss://<your address>`. Without one it plays offline with AI operators.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | 8900 | service port |
| `WEB_DIR` | empty | folder with the browser build, handed out at `/` |
| `DB_PATH` | iron-verdict.db | SQLite file |
| `PUBLIC_HOST` | host the player connected to | address handed to native clients |
| `GAME_CMD`, `GAME_CWD` | `./iron-verdict-server.x86_64 --headless` | how a match server is started |
| `GAME_PORT_MIN`, `GAME_PORT_MAX` | 20000, 20099 | match ports |
| `MAX_MATCHES` | from memory and cores | matches at once |
| `MAX_PLAYERS` | 300 | connections at once |
| `FILL_AFTER`, `RANKED_FILL_AFTER` | 8, 25 | seconds before AI operators fill empty seats |
| `MAPS` | the five shipped maps | rotation |
| `MATCH_LIMIT`, `MATCH_TIME` | 0 | override score limit or length, for testing |

`GET /health` reports players, matches and queue length.

## Tests

`npm test` starts the service with a stand-in game server and checks accounts, friends, parties, private rooms, ranked settlement and rejection of forged results.

## A standalone server

`iron-verdict-server.x86_64 --headless -- server port=8910` runs a rotating match without the service.

## How it stays fair

- The server owns movement, ammunition, damage, respawns and streaks. Clients send inputs only.
- Each client earns one input tick per server tick, so a sped-up clock gains nothing.
- Shots are checked against where targets were when the shooter saw them, capped at 300 ms.
- Enemies whom a player can neither see nor hear nor find on the radar are not sent, so there is nothing for a wall hack to draw. The game hides them until the server says where they are.
- Loadouts are checked for equipment that exists and fits the weapon.
- Results are accepted only from match servers, signed per match. Suspicious accuracy, headshot rates or packet behaviour raise a flag on the account for review.

This is server-side protection. There is no kernel driver or device attestation.
