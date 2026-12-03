"""Lexora API.  Run:  uvicorn app.main:app --reload"""
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .schemas import AskRequest, PredictRequest
from .services import assistant, documents, predictor
from .services.knowledge import kb

ROOT = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT.parent.parent / "frontend" / "dist"
MAX_UPLOAD = 5 * 1024 * 1024

app = FastAPI(title="Lexora API", version="2.0.0", description="Indian law knowledge base, Q&A, document review and case insight.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "sections": len(kb.sections)}


@app.get("/api/stats")
def stats():
    return kb.stats()


@app.get("/api/laws")
def laws(q: str = "", act: str | None = None, category: str | None = None):
    items = kb.browse(q, act, category)
    return {"count": len(items), "items": items, "acts": kb.acts, "categories": kb.categories()}


@app.get("/api/laws/{law_id}")
def law(law_id: str):
    s = kb.by_id.get(law_id)
    if not s:
        raise HTTPException(404, "Section not found")
    return {**kb.public(s), "related_items": [kb.public(kb.by_id[r]) for r in s["related"]]}


@app.get("/api/glossary")
def glossary(q: str = ""):
    ql = q.lower().strip()
    items = [g for g in kb.glossary if not ql or ql in g["term"].lower() or ql in g["meaning"].lower()]
    return {"count": len(items), "items": sorted(items, key=lambda g: g["term"].lower())}


@app.post("/api/ask")
def ask(req: AskRequest):
    return assistant.ask(req.question, [m.model_dump() for m in req.history])


@app.get("/api/suggestions")
def suggestions():
    return {"items": assistant.SUGGESTIONS}


@app.get("/api/samples")
def samples():
    names = {
        "rental_agreement": "Rental agreement",
        "employment_contract": "Employment contract",
        "legal_notice": "Legal notice",
        "fir_sample": "FIR sample",
    }
    out = []
    for key, label in names.items():
        p = ROOT / "data" / "samples" / f"{key}.txt"
        if p.exists():
            out.append({"key": key, "label": label, "text": p.read_text(encoding="utf-8")})
    return {"items": out}


@app.post("/api/documents/analyze")
async def analyze_document(file: UploadFile | None = File(default=None), text: str = Form(default=""), doc_type: str = Form(default="")):
    try:
        if file is not None and file.filename:
            data = await file.read()
            if len(data) > MAX_UPLOAD:
                raise HTTPException(413, "File too large (max 5 MB).")
            content = documents.extract_text(file.filename, data)
        else:
            content = text
        if not content.strip():
            raise HTTPException(400, "Upload a file or paste some text.")
        return documents.analyze(content, doc_type or None)
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception:
        raise HTTPException(500, "Could not read this document. Try a text-based PDF, DOCX or TXT file.")


@app.post("/api/predict")
def predict(req: PredictRequest):
    try:
        return predictor.predict(req.facts, req.role, req.case_type)
    except ValueError as e:
        raise HTTPException(422, str(e))


# ---- serve the built React app in production ---------------------------
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        f = FRONTEND_DIST / path
        return FileResponse(f if path and f.is_file() else FRONTEND_DIST / "index.html")
