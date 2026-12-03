# Lexora v2: Indian Law Assistant (full-stack web app)

A rebuild of the Lexora Streamlit prototype as a proper web application.

| Layer | Tech | Folder |
|---|---|---|
| Frontend | React 18, Vite, Tailwind CSS, React Router | `frontend/` |
| Backend | FastAPI, Pydantic, scikit-learn (TF-IDF), pypdf, python-docx | `backend/` |
| Data | JSON law database (84 sections, 15 Acts) and a legal glossary | `backend/app/data/` |

## Features (mapped to your roadmap)

| Roadmap day | What it became |
|---|---|
| Day 1 Knowledge base | `laws.json` in the Go-Through Sheet format (section, title, easy meaning, punishment, example, related sections) plus `glossary.json` |
| Day 2 RAG | Retrieval-first Q&A: exact section lookup (IPC and BNS numbers) plus TF-IDF search. An LLM is optional |
| Day 3 Document NLP | PDF/DOCX/TXT upload, type detection, clause checklist, risky wording, key facts, summary |
| Day 4 Predictor | Case Insight: transparent weighted-factor scoring with reasons (see "Why not the old ML model") |
| Day 5 UI and voice | Home, Ask Lexora, Law Sheet, Documents, Case Insight pages. Voice input and read-aloud use the browser's built-in speech APIs |

## Run it

You need Python 3.10+ and Node 18+.

```bash
# 1. Backend (terminal 1)
cd backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 2. Frontend (terminal 2)
cd frontend
npm install
npm run dev                                           # open http://localhost:5173
```

Single-server mode: `cd frontend && npm run build`, then run only the backend and open http://localhost:8000.
API docs are at http://localhost:8000/docs.

Tests: backend `cd backend && python -m pytest -q` (19 tests), frontend `cd frontend && npm test` (6 tests), browser end-to-end `node frontend/e2e/smoke.cjs` (needs `npm i -D playwright`; backend must be serving the built frontend).

## Optional LLM

Lexora works without one. To let an LLM phrase answers more naturally (it is told to use the retrieved sections only),
copy `backend/.env.example`, set `LLM_PROVIDER=ollama` (local, free) or `openai`, and export the variables before starting the backend.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/laws?q=&act=&category=` | Browse and search sections |
| GET | `/api/laws/{id}` | One section with related sections |
| GET | `/api/glossary?q=` | Legal terms |
| POST | `/api/ask` | `{question, history}` returns answer and sources |
| POST | `/api/documents/analyze` | multipart `file` or `text`, optional `doc_type` |
| POST | `/api/predict` | `{facts, role}` returns strength, factors, next steps |
| GET | `/api/stats`, `/api/health`, `/api/samples` | Helpers |

## How it works (for your viva)

**Search.** Each law section becomes one text blob. TF-IDF turns blobs and the question into word-weight vectors, and cosine similarity ranks them
(`services/knowledge.py`). If the question names a section ("section 420 IPC", "BNS 103") we look it up directly first.

**Answers.** `services/assistant.py` builds the answer from the matched sections' stored text and lists them as sources. If the best match is too weak,
it says it doesn't know instead of guessing.

**Documents.** `services/documents.py`: extract text, detect the type by keyword counts, check a clause checklist with regex patterns, flag risky phrases,
pull out dates, amounts and parties with regex, and write an extractive summary (top-scoring sentences by TF-IDF).

**Case Insight.** `services/predictor.py`: strength = 50 + sum of weights of factors found in your text, clipped to 5..95. Each factor has a label, weight and reason.
Negations are handled ("no CCTV" doesn't count as CCTV available).

### Why not the old ML model
The Day 4 classifier was trained on a few hand-written examples, so its probabilities carried no real meaning, and presenting them as court-outcome predictions would
be misleading. A transparent scoring guide is honest and easy to defend. If you later get a real dataset (e.g. Indian Kanoon judgments), a trained model can replace
`predictor.py` without changing the API.

## Limits
- 84 sections only; add more by editing `backend/app/data/laws.json` (the tests check every entry has all fields and valid links).
- BNS/BNSS/BSA equivalents and penalties are summarised from memory of the statutes and should be verified against official text before you present them.
- Scanned PDFs need Tesseract OCR; otherwise paste the text.
- Not legal advice.

## Suggested next steps
Add more Acts, user accounts and saved chats (SQLite/PostgreSQL), Whisper speech-to-text, semantic embeddings (sentence-transformers) next to TF-IDF, and deploy
(backend on Render, frontend on Vercel or served by the backend).
