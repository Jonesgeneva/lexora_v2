# Lexora v2 - Resume status (updated 22 Nov 2026)

Project: `lexora-v2/` (React + Vite + Tailwind frontend, FastAPI backend). The original repo (`Jonesgeneva/lexora`) was only read, never modified.

## Completed and verified
- Backend: `laws.json` (84 sections, 15 Acts), `glossary.json` (32 terms), knowledge.py (TF-IDF + exact lookup incl. BNS/BNSS/BSA), assistant.py (retrieval-first, optional Ollama/OpenAI, falls back to retrieval on failure), documents.py (txt/pdf/docx, clause checklists, risks, key facts, summary), predictor.py (explainable factor scoring), FastAPI routes with validation.
- Frontend: Home, Ask Lexora (history, voice in/out), Law Sheet + Glossary, Documents, Case Insight, How it works.
- README with run instructions, API table and viva notes.

## Fixed this session (found by the recovery audit)
- Hero preview card on home: was a screenshot-timing artefact, confirmed visible (e2e test).
- Summary splitting at "Rs.": fixed (abbreviation protection) + regression test.
- Related laws noise: documents and Case Insight now restrict to relevant Acts (property cases no longer show CPC 80 / IPC 120B).
- Case type: family stories were misdetected as criminal; fixed.
- Ask: follow-ups such as "and its punishment?" ignored the previous topic; fixed.

## Test results (actual)
- Backend pytest: 19 passed, 0 failed.
- Frontend vitest: 6 passed, 0 failed.
- Browser e2e (`frontend/e2e/smoke.cjs`): 22/22 passed (desktop flows + 6 pages at 390px width, no JS errors).
- Frontend production build: OK.

## Known issues / limits
- Not verified: real Ollama/OpenAI calls (only the failure fallback was tested); real scanned-PDF OCR; text PDF upload was not tested with a real PDF file.
- Google Fonts could not load in the test sandbox (fallback fonts used); they should load on a normal connection.
- Law content (84 sections, BNS/BNSS/BSA numbers, penalties) was written from memory: verify against official sources before presenting.
- Case Insight is a transparent scoring guide, not a trained model.
- Some e2e checks are weak (e.g. "out-of-scope handled" only waits for the message).

## Next steps
1. Test a real text PDF and a real LLM (Ollama) manually.
2. Verify every law entry and BNS mapping against official text; add more sections.
3. Optional: user accounts and saved chats, Whisper speech-to-text, sentence-transformer embeddings, deployment (Render + Vercel).
