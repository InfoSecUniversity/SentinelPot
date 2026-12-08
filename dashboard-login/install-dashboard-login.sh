#!/bin/sh
set -eu
[ "$(id -u)" -eq 0 ] || { echo 'Run with sudo'; exit 1; }
BASE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
[ -f /etc/sentinelpot/sentinelpot.env ] || { echo 'SentinelPot config missing'; exit 1; }
install -m 0755 -d /opt/sentinelpot
install -m 0644 "$BASE/dashboard_login.py" /opt/sentinelpot/dashboard_login.py
install -m 0644 "$BASE/sentinelpot-dashboard-login.service" /etc/systemd/system/sentinelpot-dashboard-login.service
python3 -m py_compile /opt/sentinelpot/dashboard_login.py
systemctl daemon-reload
systemctl enable --now sentinelpot-dashboard-login.service
systemctl restart sentinelpot-dashboard-login.service
systemctl --no-pager status sentinelpot-dashboard-login.service
