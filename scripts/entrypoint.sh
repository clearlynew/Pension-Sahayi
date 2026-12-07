#!/bin/sh
# Start the app as the unprivileged "app" user (uid 10001), never as root.
# Started as root (the default), it first makes sure the data folder belongs to that user: on servers that ran an older image as
# root, ./data and the database in it are root's, and the app could no longer write to them. Then it drops root for good.
set -e
APP_UID=10001
if [ "$(id -u)" = "0" ]; then
  mkdir -p /app/data
  if [ -n "$(find /app/data ! -user "$APP_UID" -print -quit)" ]; then
    chown -R "$APP_UID:$APP_UID" /app/data
  fi
  export HOME=/home/app
  exec setpriv --reuid="$APP_UID" --regid="$APP_UID" --init-groups -- "$@"
fi
exec "$@"
