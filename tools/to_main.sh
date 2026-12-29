#!/bin/bash
# Puts the finished builds on branch main, the one a host runs. On branch source, after: python3 tools/release.py host
set -e; cd "$(dirname "$0")/.."; [ -f host/web/index.html ] || { echo "run python3 tools/release.py host first"; exit 1; }
git fetch -q origin main; W=$(mktemp -d); git worktree add -q --detach "$W" origin/main
cp -r host Dockerfile .dockerignore docs "$W/"; mkdir -p "$W/server"; cp -r server/src server/test server/package.json server/package-lock.json server/start.sh server/docker-compose.yml "$W/server/"
cd "$W"; git add -A; if git diff --cached --quiet; then echo "main is up to date"; else git commit -q -m "${1:-Update the hosted build}"; git push origin HEAD:main; fi
cd - > /dev/null; git worktree remove --force "$W"
