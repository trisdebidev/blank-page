#!/bin/sh
# Dev backend. Source is mounted. pip install runs only when requirements.txt
# changes, then runserver restarts. The image is not rebuilt.
set -eu

if [ "$(id -u)" = "0" ]; then
  uid=${APP_UID:-1000}
  gid=${APP_GID:-1000}
  mkdir -p /home/app/.local
  chown -R "$uid:$gid" /home/app/.local
  exec setpriv --reuid="$uid" --regid="$gid" --clear-groups --inh-caps=-all /bin/sh "$0"
fi

cd /app/backend
export HOME=/home/app
export PATH="$HOME/.local/bin:$PATH"

req_hash() {
  sha256sum requirements.txt | awk '{print $1}'
}

install_reqs() {
  hash=$(req_hash)
  stamp="$HOME/.local/.reqhash"
  if [ ! -f "$stamp" ] || [ "$(cat "$stamp")" != "$hash" ]; then
    echo "Installing Python dependencies"
    pip install --user --disable-pip-version-check -r requirements.txt
    echo "$hash" > "$stamp"
  fi
}

pid=0
trap 'if [ "$pid" -ne 0 ]; then kill -TERM -"$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; exit 0' TERM INT

while true; do
  install_reqs
  hash=$(req_hash)
  python manage.py runserver 0.0.0.0:8000 &
  pid=$!
  restart=0
  while kill -0 "$pid" 2>/dev/null; do
    sleep 2
    if [ "$(req_hash)" != "$hash" ]; then
      echo "requirements.txt changed, restarting"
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
