# 🇮🇳 Government Scheme Eligibility Engine

> Find which Indian government schemes YOU qualify for — using NLP + RAG

![Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green?style=flat-square&logo=fastapi)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react)
![Schemes](https://img.shields.io/badge/Schemes-4700+-orange?style=flat-square)
![Deploy](https://img.shields.io/badge/Deployed-Live-success?style=flat-square)

**Live Demo:** [govt-scheme-engine.vercel.app](https://govt-scheme-engine.vercel.app)  
**API Docs:** [govt-scheme-api-ml08.onrender.com/docs](https://govt-scheme-api-ml08.onrender.com/docs)

---

## Problem

Most Indian citizens miss out on government benefits simply because they don't know which schemes they qualify for. With 4700+ schemes across agriculture, education, health, housing, and more — it's impossible to manually search through all of them.

---

## Solution

A smart web app where you either:

**Form Mode** — Enter age, income, occupation, state → get matching schemes instantly

**NLP Mode** — Type in plain English:
> *"I'm a college student from Maharashtra. What scholarships can I apply for?"*

The system understands your query, extracts intent, and returns the most relevant government schemes with benefits, documents required, and a direct apply link.

---

## Demo

| Form Mode | NLP Mode |
|-----------|----------|
| Fill structured details | Ask in natural language |
| Hard eligibility filtering | Intent extraction + RAG scoring |
| State + occupation based results | Understands occupation, state, caste, income |

---

##  Architecture (plain-English mode)

Question → LLM query rewrite → BM25 retrieval over 4,700 schemes + state filter → LLM answer citing only retrieved schemes → answers citing unknown numbers are dropped.

Form mode calls the myscheme.gov.in API with state and occupation filters. It does not use the LLM, and does not yet filter by age or income.

## Evaluation


`cd backend && python eval.py` (40 hand-written questions, including Hinglish)

| Retriever | hit@5 | MRR |
|---|---|---|
| Keyword scoring | 11/40 | 0.21 |
| BM25 | 21/40 | 0.45 |
| BM25 + LLM rewrite (rank fusion) | 28/40 | 0.52 |

The prompts and retrieval were tuned on these same 40 questions, so the score on new queries may be lower.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python + FastAPI |
| NLP Engine | BM25 retrieval + LLM (gpt-oss-20b on Groq) |
| Data Source | myscheme.gov.in API (4700+ schemes) |
| Frontend | React + Vite |
| Backend Deploy | Render (Free) |
| Frontend Deploy | Vercel (Free) |

---

##  Project Structure

```
govt-scheme-engine/
│
├── backend/
│   ├── main.py              ← FastAPI app, all API routes
│   ├── rag_engine.py        ← NLP intent extraction + RAG scoring
│   ├── schemes_data.py      ← Fallback: 22 hardcoded schemes
│   ├── fetch_schemes.py     ← Script to fetch 4700+ schemes from myscheme.gov.in
│   ├── requirements.txt     ← Python dependencies
│   └── .python-version      ← Force Python 3.11
│
└── frontend/
    └── src/
        └── App.jsx          ← Full React UI (Form + NLP mode)
```

---

## How to Run Locally

### Backend

```bash
cd backend
pip install -r requirements.txt

# Optional: fetch all 4700+ schemes (run once)
python fetch_schemes.py

# Start server
uvicorn main:app --reload
```

Backend runs at → `http://localhost:8000`  
Swagger docs at → `http://localhost:8000/docs`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at → `http://localhost:5173`

> ⚠️ Start backend first, then frontend. Keep both terminals open.

---

##  API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/schemes/form` | Structured eligibility check |
| POST | `/schemes/nlp` | Natural language query |
| GET | `/schemes/info` | Dataset info |
| GET | `/docs` | Swagger UI |

### Example — Form Request
```json
POST /schemes/form
{
  "age": 22,
  "income": 150000,
  "occupation": "student",
  "state": "Maharashtra"
}
```

### Example — NLP Request
```json
POST /schemes/nlp
{
  "query": "I am a farmer from Haryana looking for crop loan schemes"
}
```

---

## Challenges Faced

- **Government API blocking** — myscheme.gov.in blocked direct requests. Cracked it by inspecting browser network headers and finding the hidden `x-api-key`
- **4700+ scheme collection** — Built a 65-keyword sweep script to collect schemes across every category and deduplicate by ID
- **Same results bug** — Fixed by switching from local JSON scoring to live API filters, making results genuinely different per state/occupation
- **Python 3.14 on Render** — pydantic-core didn't support Python 3.14. Fixed by forcing Python 3.11 via `.python-version`
- **Node.js version** — Vite 6 required Node 20.19+ but system had 20.12. Fixed by using Vite 4

---

##  Dataset

- **Source:** [myscheme.gov.in](https://www.myscheme.gov.in) — Official Government of India portal
- **Total Schemes:** 4700+ unique schemes
- **Categories:** Agriculture, Education, Health, Housing, Employment, Skill, Women & Child, Pension, Business, Welfare, and more
- **States Covered:** All 28 states + Union Territories
- **Central + State schemes** both included

---

##  Future Improvements

- [ ] Multilingual support (Hindi queries)
- [ ] Semantic search using sentence-transformers + FAISS
- [ ] User profiles — save details, get scheme alerts
- [ ] SMS/WhatsApp bot for rural users
- [ ] Scheme comparison feature

---

## Author

**Tanvi Parakh**  
[GitHub](https://github.com/tanviparakh17) · [LinkedIn](https://linkedin.com/in/tanviparakh17)

---

##  If this helped you, give it a star!

This project was built to help Indian citizens discover government schemes they're entitled to but never knew about.
