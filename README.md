# Iron Verdict

A first-person military shooter for phones and browsers: five maps, five modes, bots, private rooms with a code, ranked play, friends and parties.

This branch is what runs online. The game itself, with its art, maps and tools, is on branch [`source`](../../tree/source).

## Put it online

On [Railway](https://railway.com):

1. Sign in with GitHub, choose **New Project**, then **Deploy from GitHub repo**, and pick this repository
2. When the build is done, open the service, then **Settings → Networking → Generate Domain**. That address is the game, send it to your friends
3. Under **Settings → Regions** pick the one closest to your players
4. To keep accounts and rankings when you update, attach a **Volume** with the mount path `/data`

Any other host that builds a Dockerfile and allows WebSockets works too. [docs/SERVER.md](docs/SERVER.md) has the details.

## What is here

| | |
|---|---|
| `Dockerfile` | One container for everything |
| `host/` | The finished builds: the page players open and the match server |
| `server/` | Accounts, friends, matchmaking, private rooms and rankings (Node 22), with tests |
| `docs/` | Hosting guide, credits and licences |

Changes are made on `source`. There, `python3 tools/release.py host` followed by `tools/to_main.sh` brings them here, and the host rebuilds by itself.
