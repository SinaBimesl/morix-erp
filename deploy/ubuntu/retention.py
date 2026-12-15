"""Select this job's snapshots older than 30 elapsed UTC days."""
import json
import re
import sys
from datetime import UTC, datetime, timedelta

cutoff = datetime.now(UTC) - timedelta(days=30)
with open(sys.argv[1], encoding="utf-8") as source:
    snapshots = json.load(source)
expired = []
for snapshot in snapshots:
    timestamp = datetime.fromisoformat(snapshot["time"].replace("Z", "+00:00"))
    if timestamp.tzinfo is None:
        raise ValueError("snapshot timestamp requires a timezone")
    if timestamp < cutoff:
        identifier = snapshot["id"]
        if not re.fullmatch(r"[a-f0-9]{64}", identifier):
            raise ValueError("invalid restic snapshot ID")
        expired.append(identifier)
for identifier in expired:
    print(identifier)
