#Script that generates a report showing
#Total Hits
#Source IP addresses
#Mmost targeted services
#Attack classifications
#latest recorded activity
sudo python3 - <<'PY'
import json
from collections import Counter

path = "/var/lib/sentinelpot/events.jsonl"

events = []

with open(path) as f:
    for line in f:
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue

print("\n=== SentinelPot Attack Report ===")
print(f"Total Events: {len(events)}")

print("\n=== Source IP Addresses ===")
for ip, count in Counter(e["ip"] for e in events).most_common():
    print(f"{ip}: {count} hits")

print("\n=== Targeted Services ===")
for service, count in Counter(e["service"] for e in events).most_common():
    print(f"{service}: {count} hits")

print("\n=== Attack Categories ===")
for kind, count in Counter(e["kind"] for e in events).most_common():
    print(f"{kind}: {count} hits")

print("\n=== Latest Events ===")
for event in events[-25:]:
    print(
        f"{event['ts']} | "
        f"{event['ip']} | "
        f"{event['service']} | "
        f"{event['kind']}"
    )
PY
