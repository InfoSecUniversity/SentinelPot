#Script that generates a report showing
#Total Hits
#Source IP addresses
#Mmost targeted services
#Attack classifications
#latest recorded activity
sudo python3 - <<'PY'
import json
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

LOG_FILE = Path("/var/lib/sentinelpot/events.jsonl")
LOCAL_TZ = ZoneInfo("America/Detroit")

events = []

print("\n" + "=" * 55)
print("          SENTINELPOT ATTACK REPORT")
print("=" * 55)

if LOG_FILE.exists():
    with LOG_FILE.open() as f:
        for line in f:
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue

print("\n=== SUMMARY ===")
print(f"Total Events: {len(events)}")
print(f"Unique IPs: {len(set(e.get('ip') for e in events))}")

print("\n=== TOP SOURCE IP ADDRESSES ===")
for ip, count in Counter(
    e.get("ip", "Unknown") for e in events
).most_common(20):
    print(f"{ip:<20} {count} hits")

print("\n=== TARGETED SERVICES ===")
for service, count in Counter(
    e.get("service", "Unknown") for e in events
).most_common():
    print(f"{service.upper():<12} {count} hits")

print("\n=== ATTACK CATEGORIES ===")
for kind, count in Counter(
    e.get("kind", "Unknown") for e in events
).most_common():
    print(f"{kind:<25} {count}")

print("\n=== LATEST 15 EVENTS (EASTERN TIME) ===")

for event in events[-30:]:
    try:
        utc_time = datetime.fromisoformat(event["ts"])

        if utc_time.tzinfo is None:
            utc_time = utc_time.replace(
                tzinfo=ZoneInfo("UTC")
            )

        local_time = utc_time.astimezone(LOCAL_TZ)

        formatted_time = local_time.strftime(
            "%Y-%m-%d %I:%M:%S %p %Z"
        )

    except (ValueError, KeyError, TypeError):
        formatted_time = "Unknown Time"

    print(
        f"{formatted_time} | "
        f"{event.get('ip', 'Unknown')} | "
        f"{event.get('service', 'Unknown')} | "
        f"{event.get('kind', 'Unknown')}"
    )

print("\n" + "=" * 55)
print("       END OF SENTINELPOT REPORT")
print("=" * 55 + "\n")
PY
