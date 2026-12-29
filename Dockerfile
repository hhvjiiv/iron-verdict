# Iron Verdict online in one container: the page players open, matchmaking, and one game server process for every match.
# host/ holds the finished builds, written by: python3 tools/release.py host
FROM node:22-bookworm-slim AS parts
COPY host/game /parts
RUN cat /parts/server.gz.* | gunzip > /iron-verdict-server && chmod 755 /iron-verdict-server

FROM node:22-bookworm-slim
RUN useradd --create-home verdict && mkdir -p /data
WORKDIR /srv/service
COPY server/package.json server/package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund
COPY server/src ./src
COPY server/start.sh ./
COPY host/web /srv/web
COPY --from=parts /iron-verdict-server /srv/game/iron-verdict-server
ENV PORT=8900 DB_PATH=/data/iron-verdict.db WEB_DIR=/srv/web GAME_CWD=/srv/game GAME_CMD="/srv/game/iron-verdict-server --headless"
EXPOSE 8900
HEALTHCHECK --interval=30s CMD node -e "fetch('http://127.0.0.1:'+process.env.PORT+'/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
ENTRYPOINT ["./start.sh"]
CMD ["node", "--disable-warning=ExperimentalWarning", "src/index.js"]
