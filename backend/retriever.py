"""BM25 retrieval over schemes_full.json: metadata index, synonym expansion, state filter. Pure Python."""
import json, math, os, re
from collections import Counter, defaultdict

with open(os.path.join(os.path.dirname(__file__), "schemes_full.json"), encoding="utf-8") as f:
    SCHEMES = json.load(f)

# Words that say nothing about a scheme. "money" and "cash" were pulling in unrelated savings schemes.
STOP = set("""a an the i am is are of for to in on from my me we what which can get apply any
scheme schemes government govt help want need and or with do does there money cash please give tell
mujhe mera meri mere hai hain kya chahiye ka ke ki ko se mein liye aur""".split())

# Everyday words (English, Hindi, Hinglish) mapped to words that official scheme texts use.
# Expansions get half weight, so the original word still matters most.
SYNONYMS = {
    # street vendors
    "thela": ["street", "vendor"], "rehdi": ["street", "vendor"], "rehri": ["street", "vendor"],
    "cart": ["street", "vendor"], "hawker": ["vendor"],
    # money and loans
    "karz": ["loan", "credit"], "karza": ["loan", "credit"], "udhaar": ["loan", "credit"],
    "paisa": ["loan", "financial", "assistance"], "paise": ["loan", "financial", "assistance"],
    "dukan": ["shop", "business"],
    # students
    "chatra": ["student", "scholarship"], "chhatra": ["student", "scholarship"],
    "padhai": ["education", "scholarship"],
    # farming
    "kisan": ["farmer", "agriculture"], "kheti": ["farmer", "agriculture"],
    "fasal": ["crop", "farmer"], "bima": ["insurance"],
    # women
    "vidhwa": ["widow"], "mahila": ["women"], "aurat": ["women"],
    "garbhvati": ["pregnant", "maternity"], "garbh": ["pregnant", "maternity"],
    # old age
    "budhape": ["old", "age", "pension"], "budhapa": ["old", "age", "pension"],
    # health
    "dawai": ["medicine", "health"], "ilaj": ["treatment", "health"], "ilaaj": ["treatment", "health"],
    "aspatal": ["hospital", "health"],
    # cooking gas
    "cylinder": ["lpg", "gas"], "chulha": ["lpg", "gas"],
    # jobs and skills
    "naukri": ["employment", "job"], "rozgar": ["employment"], "sikhlai": ["training", "skill"],
    # artisans
    "silai": ["tailor", "artisan"], "darzi": ["tailor", "artisan"],
    # housing
    "ghar": ["housing", "house"], "makaan": ["housing", "house"],
}

def _stem(w):
    # Strip plural "s" but keep words like "business", "status", "bus"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w

def tokens(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]

def query_weights(text):
    base = tokens(text)
    w = {t: 1.0 for t in base}
    for t in base:
        for syn in SYNONYMS.get(t, []):
            for s2 in tokens(syn):
                w.setdefault(s2, 0.5)
    return w

# Index name, description, category, ministry, state, level and tags (name counted twice)
INDEX, LENGTHS = defaultdict(list), []
for i, s in enumerate(SCHEMES):
    fields = [s["name"], s["name"], s.get("description", ""), s.get("category", ""),
              s.get("ministry", ""), s.get("state", ""), s.get("level", ""), *s.get("tags", [])]
    doc = tokens(" ".join(str(f) for f in fields))
    LENGTHS.append(len(doc))
    for term, tf in Counter(doc).items():
        INDEX[term].append((i, tf))
AVG = sum(LENGTHS) / len(LENGTHS)

def search(query, state=None, k=8, k1=1.5, b=0.75):
    scores = defaultdict(float)
    for term, qw in query_weights(query).items():
        postings = INDEX.get(term, [])
        if not postings:
            continue
        idf = math.log(1 + (len(SCHEMES) - len(postings) + 0.5) / (len(postings) + 0.5))
        for i, tf in postings:
            scores[i] += qw * idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * LENGTHS[i] / AVG))
    # National schemes are open in every state, so rank them a little higher (tune 1.2 to 1.4 if needed)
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