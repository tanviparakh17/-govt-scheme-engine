import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
state, *terms = sys.argv[1:]
schemes = json.loads(Path(__file__).with_name("schemes_full.json").read_text(encoding="utf-8"))

matches = []
for s in schemes:
    central = "central" in str(s.get("level", "")).lower()
    if not central and state.lower() not in str(s.get("state", "")).lower():
        continue
    text = " ".join(str(s.get(k) or "") for k in ("name", "description", "benefits", "tags")).lower()
    if all(any(word in text for word in term.lower().split("|")) for term in terms):
        matches.append(s)

for s in matches:
    print(f"{s.get('id')} | {s.get('level')} | {s.get('name')}")
print("Total:", len(matches))