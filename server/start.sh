#!/bin/sh
# Disks attached by a host belong to root. Hand the data folder to the service's own user, then stop being root.
if [ "$(id -u)" = 0 ]; then mkdir -p /data && chown -R verdict:verdict /data && exec setpriv --reuid=verdict --regid=verdict --init-groups env HOME=/home/verdict "$@"; fi
exec "$@"
