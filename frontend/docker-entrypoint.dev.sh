#!/bin/sh
# Dev frontend. Source is mounted. npm ci runs only when the lockfile changes,
# then Vite restarts. Python-style image rebuilds are not required.
set -eu

cd /app

lock_hash() {
  sha256sum package-lock.json | awk '{print $1}'
}

install_deps() {
  hash=$(lock_hash)
  stamp=node_modules/.lockhash
  if [ ! -x node_modules/.bin/vite ] || [ ! -f "$stamp" ] || [ "$(cat "$stamp")" != "$hash" ]; then
    echo "Installing npm dependencies"
    npm ci
    echo "$hash" > "$stamp"
  fi
}

pid=0
trap 'if [ "$pid" -ne 0 ]; then kill -TERM -"$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; exit 0' TERM INT

while true; do
  install_deps
  hash=$(lock_hash)
  npm run dev -- --host 0.0.0.0 --port 5173 &
  pid=$!
  restart=0
  while kill -0 "$pid" 2>/dev/null; do
    sleep 2
    if [ "$(lock_hash)" != "$hash" ]; then
      echo "package-lock.json changed, restarting Vite"
      kill -TERM -"$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
      wait "$pid" 2>/dev/null || true
      restart=1
      break
    fi
  done
  if [ "$restart" -eq 1 ]; then
    pid=0
    continue
  fi
  wait "$pid" || exit $?
  exit $?
done
