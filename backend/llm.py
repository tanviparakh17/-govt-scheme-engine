"""LLM steps: rewrite the query for retrieval, then answer only from retrieved schemes."""
import json, os, re
import requests

# Any OpenAI-compatible endpoint works. Set these as environment variables.
URL = os.getenv("LLM_URL", "https://api.groq.com/openai/v1/chat/completions")
MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
KEY = os.getenv("LLM_API_KEY", "")

REWRITE_PROMPT = (
    "You write search queries for a database of Indian government schemes. The user writes in "
    "English, Hindi or Hinglish. Work out what kind of help they need, then reply with 5 to 10 "
    "English words that an official scheme description would use for it, for example the formal "
    "name of their occupation and the type of benefit (loan, pension, insurance, subsidy, training). "
    "No state names, no filler words like 'India' or 'yojana'. Reply with the words only.")

def chat(system, user):
    r = requests.post(URL, timeout=30, headers={"Authorization": f"Bearer {KEY}"}, json={
        "model": MODEL, "temperature": 0,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()

def rewrite(query):
    return chat(REWRITE_PROMPT, query)

def answer(query, schemes, state=None):
    context = "\n".join(f"[{n}] {s['name']} ({s['state']}): {s['description'].strip()}"
                        for n, s in enumerate(schemes, 1))
    if state:
        state_rule = (f"The user lives in {state}. Do not ask which state they live in. "
                      f"Treat {state} schemes and Central schemes as relevant. ")
    else:
        state_rule = ("The question names no state. List Central schemes first, name the state for each "
                      "State scheme, and ask which state the user lives in. ")
    text = chat(
        "Answer using ONLY the numbered schemes. Cite each claim like [2]. "
        "Write plain text only: no markdown, no asterisks, no bold, no bullet symbols. "
        "Put each scheme on its own line starting with its name, then a short sentence. "
        "Talk only about the numbered schemes. Do not say that other schemes do not exist or do not match. "
        "The text has no full eligibility rules, so say 'may be relevant', never 'you are eligible'. "
        "If none fit, say so. "
        + state_rule +
        "Mention limits like women only or BPL only. Under 150 words, in the user's language.",
        f"Question: {query}\n\nSchemes:\n{context}")
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", text)}
    return text, sorted(n for n in cited if not 1 <= n <= len(schemes))
