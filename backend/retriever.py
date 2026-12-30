"""BM25 retrieval over schemes_full.json, with a state filter. Pure Python."""
import json, math, os, re
from collections import Counter, defaultdict

with open(os.path.join(os.path.dirname(__file__), "schemes_full.json"), encoding="utf-8") as f:
    SCHEMES = json.load(f)

STOP = set("a an the i am is are of for to in on from my me we what which can get apply any "
           "scheme schemes government govt help want need and or with do does there".split())

def tokens(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOP]

INDEX, LENGTHS = defaultdict(list), []
for i, s in enumerate(SCHEMES):
    doc = tokens(" ".join([s["name"], s["name"], s["description"], s["category"], *s["tags"]]))
    LENGTHS.append(len(doc))
    for term, tf in Counter(doc).items():
        INDEX[term].append((i, tf))
AVG = sum(LENGTHS) / len(LENGTHS)

def search(query, state=None, k=8, k1=1.5, b=0.75):
    scores = defaultdict(float)
    for term in set(tokens(query)):
        postings = INDEX.get(term, [])
        idf = math.log(1 + (len(SCHEMES) - len(postings) + 0.5) / (len(postings) + 0.5))
        for i, tf in postings:
            scores[i] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * LENGTHS[i] / AVG))
    # National schemes are open in every state, so rank them a little higher
    for i in scores:
        if SCHEMES[i]["level"] == "Central":
            scores[i] *= 1.4
    hits = []
    for i in sorted(scores, key=scores.get, reverse=True):
        s = SCHEMES[i]
        if state and s["level"] != "Central" and state not in s["state"] and s["state"] != "All":
            continue
        hits.append(s)
        if len(hits) == k:
            break
    return hits
