# Working on this repository

- `main` is only what runs online: Dockerfile, `server/`, `docs/` and the finished builds in `host/`. Do not edit `host/` by hand
- The project is on branch `source`: Godot 4.8 game in `game/`, matchmaking service in `server/`, art and build tools in `tools/`. Its README explains building, testing and the speed rules for phones
- To release: on `source` run `python3 tools/release.py host`, test the container, then `tools/to_main.sh "what changed"`. Pushing to `main` makes the host rebuild, which ends running matches
- The Android app is on branch `android`, in Git LFS. Its README explains how to make the next version, which has to be signed with the same key
- `server/test` runs with `npm test` in `server/`
