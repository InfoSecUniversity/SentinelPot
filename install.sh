#!/bin/sh
set -eu
if [ "$(id -u)" -ne 0 ]; then echo 'Run with sudo'; exit 1; fi
BASE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
id sentinelpot >/dev/null 2>&1 || useradd --system --home-dir /var/lib/sentinelpot --shell /usr/sbin/nologin sentinelpot
install -d -m 0755 /opt/sentinelpot
install -m 0644 "$BASE/sentinelpot.py" /opt/sentinelpot/sentinelpot.py
install -d -m 0750 -o sentinelpot -g sentinelpot /var/lib/sentinelpot
install -d -m 0750 /etc/sentinelpot
if [ ! -e /etc/sentinelpot/sentinelpot.env ]; then
  TOKEN=$(python3 -c 'import secrets;print(secrets.token_urlsafe(36))')
  printf 'SENTINEL_TOKEN=%s\nSENTINEL_DATA=/var/lib/sentinelpot\n' "$TOKEN" > /etc/sentinelpot/sentinelpot.env
  chmod 0600 /etc/sentinelpot/sentinelpot.env
fi
install -m 0644 "$BASE/sentinelpot.service" /etc/systemd/system/sentinelpot.service
systemctl daemon-reload
systemctl enable --now sentinelpot.service
printf 'Installed. Token is in /etc/sentinelpot/sentinelpot.env. Check: systemctl status sentinelpot\n'
