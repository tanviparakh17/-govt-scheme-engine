import json
import sys
import time
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
URL = "https://govt-scheme-api-ml08.onrender.com/schemes/nlp"
OUT = HERE / "heldout_results.json"

if OUT.exists():
    sys.exit("heldout_results.json already exists. Baseline run is not overwritten.")

questions = [q.strip() for q in (HERE / "heldout.txt").read_text(encoding="utf-8-sig").splitlines() if q.strip()]
answers = {}
for line in (HERE / "heldout_answers.txt").read_text(encoding="utf-8-sig").splitlines():
    if "|" in line:
        num, ids = line.split("|", 1)
        answers[int(num)] = [i.strip() for i in ids.split(",")]

results, hits, rr, scored = [], 0, 0.0, 0
for n, question in enumerate(questions, 1):
    response = requests.post(URL, json={"query": question}, timeout=120)
    response.raise_for_status()
    data = response.json()
    top = data["schemes"]
    results.append({"n": n, "query": question, "intent": data["extracted_intent"], "schemes": top})

    print(f"\nQ{n}: {question}")
    print("State:", data["extracted_intent"].get("state"))
    for rank, s in enumerate(top, 1):
        mark = "*" if s["id"] in answers[n] else " "
        print(f" {mark}{rank}. [{s.get('state')}] {s['name']}")

    if answers[n][0] not in ("NONE", "VAGUE"):
        scored += 1
        ranks = [r for r, s in enumerate(top, 1) if s["id"] in answers[n]]
        if ranks:
            hits += 1
            rr += 1 / ranks[0]
    time.sleep(20)

OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nhit@5: {hits}/{scored}   MRR: {rr / scored:.2f}")