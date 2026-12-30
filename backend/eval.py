"""hit@5 and MRR for the retrievers. Run: python eval.py (add LLM_API_KEY for the LLM ones)."""
import json, os, time
import requests
import llm, rag_engine, retriever
from main import extract_intent

CASES = [
    ("pm kisan income support for farmers", "PM-KISAN"),
    ("post matric scholarship for SC students", "Post-Matric Scholarship for SC"),
    ("loan for a street vendor", "SVANidhi"),
    ("pension for a widow", "Widow Pension"),
    ("crop insurance for my farm", "Fasal Bima"),
    ("seed funding for my startup", "Seed Fund Scheme- For Startups"),
    ("health insurance for a poor family", "Jan Arogya"),
    ("my harvest got destroyed by rain, any protection?", "Fasal Bima"),
    ("I sell vegetables on a cart and need money", "SVANidhi"),
    ("hospital bills are too costly for our family", "Jan Arogya"),
    ("kisan ko har saal paisa milne wali yojana", "PM-KISAN"),
    ("thela lagane ke liye karz chahiye", "SVANidhi"),
    ("vidhwa mahila ke liye pension", "Widow Pension"),
    ("fasal kharab hone par bima", "Fasal Bima"),
    ("pension after 60 for unorganised workers", "Shram Yogi"),
    ("guaranteed monthly pension I can contribute to", "Atal Pension"),
    ("loan to start a small business", "Mudra"),
    ("free gas connection for a poor household", "Ujjwala"),
    ("cash benefit for pregnant women", "Matru Vandana"),
    ("help for carpenters and traditional artisans", "Vishwakarma"),
    ("accidental death insurance at low premium", "Suraksha Bima"),
    ("cheap life insurance", "Jeevan Jyoti"),
    ("open a bank account with zero balance", "Jan Dhan"),
    ("free job skill training for youth", "Kaushal Vikas"),
    ("bank loan for SC or women entrepreneurs", "Stand-Up India"),
    ("kisan credit card", "Kisan Credit Card"),
    ("old age pension in Maharashtra", "Old Age Pension Scheme (Maharashtra)"),
    ("my mother cooks on firewood, can she get a cylinder?", "Ujjwala"),
    ("I am expecting a baby, any money support?", "Matru Vandana"),
    ("my father is a tailor, can he get tools or a loan?", "Vishwakarma"),
    ("I drive an auto, what happens to my family if I have an accident?", "Suraksha Bima"),
    ("I want to open my own shop but have no capital", "Mudra"),
    ("I work as a maid, how will I manage when I am old?", "Shram Yogi"),
    ("gas cylinder free me kaise milega", "Ujjwala"),
    ("garbhvati mahila ko paise wali yojana", "Matru Vandana"),
    ("dukan kholne ke liye loan", "Mudra"),
    ("budhape ke liye pension yojana", "Atal Pension"),
    ("bank khata bina paise ke", "Jan Dhan"),
    ("naukri ke liye free training", "Kaushal Vikas"),
    ("silai ka kaam karne walon ke liye madad", "Vishwakarma"),
]

CACHE_FILE = "rewrites.json"
CACHE = {}
if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, encoding="utf-8") as f:
        CACHE = json.load(f)

def rewrite(q):
    """Saved rewrites are reused. Waits and retries when Groq says 429 (too many requests)."""
    key = f"{llm.MODEL}|{llm.REWRITE_PROMPT}|{q}"
    for attempt in range(6):
        if key in CACHE:
            return CACHE[key]
        try:
            CACHE[key] = llm.rewrite(q)
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(CACHE, f, ensure_ascii=False, indent=1)
        except requests.HTTPError as e:
            wait = float(e.response.headers.get("retry-after", 10))
            if e.response.status_code != 429 or wait > 120 or attempt == 5:
                print("Groq error:", e.response.text)
                raise
            print(f"   rate limited, waiting {wait:.0f}s...")
            time.sleep(wait + 1)
    return CACHE[key]

def search(text, q, k=5):
    return retriever.search(text, state=extract_intent(q)["state"], k=k)

def fused(q):
    """Search the question and the rewrite separately, then combine the two rankings."""
    scores, found = {}, {}
    for text in (q, rewrite(q)):
        for rank, s in enumerate(search(text, q, k=20), 1):
            scores[s["id"]] = scores.get(s["id"], 0) + 1 / (60 + rank)
            found[s["id"]] = s
    return [found[i] for i in sorted(scores, key=scores.get, reverse=True)[:5]]

def evaluate(name, fn, show_rewrite=False):
    ranks, misses = [], []
    for q, gold in CASES:
        names = [s["name"] for s in fn(q)][:5]
        rank = next((i for i, n in enumerate(names, 1) if gold.lower() in n.lower()), 0)
        ranks.append(rank)
        if not rank:
            misses.append(q)
    n = len(CASES)
    print(f"\n{name}: hit@5 {sum(r > 0 for r in ranks)}/{n}, MRR {sum(1 / r for r in ranks if r) / n:.2f}")
    for q in misses:
        print("   missed:", q)
        if show_rewrite:
            print("      LLM wrote:", " ".join(rewrite(q).split()))

evaluate("old keyword scoring", lambda q: rag_engine.get_schemes_by_nlp(q, top_k=5)[0])
evaluate("BM25", lambda q: search(q, q))
if llm.KEY and llm.MODEL:
    evaluate("BM25 + rewrite (joined)", lambda q: search(q + " " + rewrite(q), q))
    evaluate("BM25 + rewrite (combined rankings)", fused, show_rewrite=True)
