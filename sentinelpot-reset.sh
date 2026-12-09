#This removes all the stats and ip address. 
#!/bin/bash
set -euo pipefail

DATA="/var/lib/sentinelpot"
DB="$DATA/events.db"
LOG="$DATA/events.jsonl"
BACKUP="$DATA/backups/$(date +%Y%m%d-%H%M%S)"

SERVICES=(sentinelpot sentinelpot-dashboard-login)

restart_services() {
    echo "Starting SentinelPot services..."
    systemctl start "${SERVICES[@]}"
}

on_exit() {
    status=$?
    if [ "$status" -ne 0 ]; then
        echo "Reset failed. Attempting to restart services."
        restart_services || true
    fi
}

if [ "$(id -u)" -ne 0 ]; then
    echo "Please run with sudo."
    exit 1
fi

echo "================================="
echo " SentinelPot Attack History Reset"
echo "================================="

if [ ! -f "$DB" ] || [ ! -f "$LOG" ]; then
    echo "ERROR: Attack database or log file missing."
    exit 1
fi

read -r -p "Delete all captured attack events? (yes/no): " ANSWER

if [ "$ANSWER" != "yes" ]; then
    echo "Reset cancelled."
    exit 0
fi

trap on_exit EXIT

echo "[1/6] Stopping services..."
systemctl stop "${SERVICES[@]}"

echo "[2/6] Creating backups..."
mkdir -p "$BACKUP"
cp -p "$DB" "$BACKUP/events.db"
cp -p "$LOG" "$BACKUP/events.jsonl"

echo "Backup saved to: $BACKUP"

echo "[3/6] Clearing SQLite attack events..."

python3 - "$DB" <<'PY'
import sqlite3
import sys

db = sys.argv[1]

with sqlite3.connect(db) as conn:
    conn.execute("DELETE FROM events")
    conn.commit()

print("SQLite attack history cleared.")
PY

echo "[4/6] Clearing JSONL attack log..."
truncate -s 0 "$LOG"

echo "[5/6] Verifying database..."

python3 - "$DB" <<'PY'
import sqlite3
import sys

with sqlite3.connect(sys.argv[1]) as conn:
    count = conn.execute(
        "SELECT COUNT(*) FROM events"
    ).fetchone()[0]

print("Remaining attack events:", count)

if count != 0:
    raise SystemExit("ERROR: Database was not cleared.")
PY

echo "[6/6] Restarting services..."
restart_services

echo ""
echo "Service status:"
systemctl is-active "${SERVICES[@]}"

trap - EXIT

echo ""
echo "================================="
echo " SentinelPot Reset Complete!"
echo "================================="
echo "Old attack events removed."
echo "Backups preserved."
echo "New attacks will be captured."
