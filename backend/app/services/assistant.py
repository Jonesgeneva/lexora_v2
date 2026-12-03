"""Ask Lexora: retrieval-first question answering.

Flow:  question -> exact section lookup + TF-IDF search -> compose answer from
the knowledge base.  If an LLM is configured (LLM_PROVIDER=ollama|openai) it only
*rewrites* the retrieved text in a friendlier way. It never invents law because
it is told to use the supplied context only.  If the LLM is off or fails, the
retrieval answer is returned, so the app always works.
"""
from __future__ import annotations

import os
import re

import httpx

from .knowledge import kb

MIN_SCORE = 0.07

GREETING = re.compile(r"^\s*(hi|hello|hey|namaste|good (morning|evening|afternoon)|thanks|thank you)\b", re.I)
HARMFUL = re.compile(r"(escape (from )?(the )?police|destroy (the )?evidence|hide (the )?evidence|avoid arrest|get away with)", re.I)
WANTS_PUNISHMENT = re.compile(r"punish|penalt|sentence|jail|imprison|how many years|fine\b", re.I)
FOLLOWUP = re.compile(r"\b(it|its|this|that|they|those|these|same|also|and|then|what about)\b", re.I)
WANTS_PROCEDURE = re.compile(r"how (to|do|can)|procedure|steps|process|file|apply", re.I)

SUGGESTIONS = [
    "What is the punishment for cheating under section 420?",
    "My cheque bounced. What should I do?",
    "How do I file a consumer complaint?",
    "What is anticipatory bail?",
    "What notice must a landlord give to evict a tenant?",
    "What is the difference between murder and culpable homicide?",
]

DISCLAIMER = "General legal information only, not legal advice. Please verify with the official text of the law or consult a licensed advocate."


def _sentence(s: dict, punishment_first: bool) -> str:
    head = f"{s['act']} {s['section']} ({s['title']}). "
    parts = [s["meaning"]]
    pun = s["punishment"]
    if pun and not pun.startswith("Not applicable"):
        parts = [f"Punishment: {pun}", s["meaning"]] if punishment_first else parts + [f"Punishment: {pun}"]
    if s.get("new_code"):
        parts.append(f"Under the newer code this is {s['new_code']}.")
    if s.get("example"):
        parts.append(f"Example: {s['example']}")
    return head + " ".join(parts)


def _retrieval_answer(question: str, hits: list[dict]) -> str:
    punishment_first = bool(WANTS_PUNISHMENT.search(question))
    text = _sentence(hits[0], punishment_first)
    others = [f"{h['act']} {h['section']}" for h in hits[1:3]]
    if others:
        text += f"\n\nYou may also want to read: {', '.join(others)}."
    return text


def _llm_answer(question: str, hits: list[dict], history: list[dict]) -> str | None:
    provider = os.getenv("LLM_PROVIDER", "none").lower()
    if provider not in {"ollama", "openai"}:
        return None
    context = "\n\n".join(
        f"[{h['act']} s.{h['section']}] {h['title']}\nMeaning: {h['meaning']}\nPunishment: {h['punishment']}\nExample: {h['example']}"
        for h in hits[:3]
    )
    system = (
        "You are Lexora, an assistant that explains Indian law in simple English. "
        "Answer ONLY using the CONTEXT. If the context does not answer the question, say so. "
        "Keep it under 150 words, mention the section numbers, and do not claim to be a lawyer."
    )
    messages = [{"role": "system", "content": system}]
    for m in history[-4:]:
        if m.get("role") in {"user", "assistant"}:
            messages.append({"role": m["role"], "content": str(m.get("content", ""))[:800]})
    messages.append({"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {question}"})
    try:
        if provider == "ollama":
            r = httpx.post(
                os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/chat",
                json={"model": os.getenv("LLM_MODEL", "llama3.2"), "messages": messages, "stream": False},
                timeout=60,
            )
            r.raise_for_status()
            return r.json()["message"]["content"].strip()
        r = httpx.post(
            os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/chat/completions",
            headers={"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY', '')}"},
            json={"model": os.getenv("LLM_MODEL", "gpt-4o-mini"), "messages": messages, "temperature": 0.2},
            timeout=60,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None  # fall back to the retrieval answer


def ask(question: str, history: list[dict] | None = None) -> dict:
    history = history or []
    q = question.strip()

    if GREETING.match(q) and len(q.split()) <= 4:
        return {
            "answer": "Hello! I am Lexora. Ask me about an Indian law or section, for example: 'What is section 420 IPC?' or 'How do I file a consumer complaint?'",
            "sources": [], "mode": "chat", "suggestions": SUGGESTIONS[:4], "disclaimer": DISCLAIMER,
        }

    if HARMFUL.search(q):
        return {
            "answer": "I can't help with avoiding the police or hiding evidence. If you are worried about an arrest, the lawful options are to speak to a lawyer, and where applicable, apply for anticipatory bail (CrPC s.438 / BNSS s.482). You also have the rights listed in Article 22 of the Constitution.",
            "sources": [kb.public(kb.by_id["crpc-438"]), kb.public(kb.by_id["const-22"])],
            "mode": "safety", "suggestions": ["What is anticipatory bail?", "What are the rights of an arrested person?"], "disclaimer": DISCLAIMER,
        }

    # short follow-ups such as "and its punishment?" are answered about the previous topic
    prev_user = [m["content"] for m in history if m.get("role") == "user"]
    followup = bool(prev_user) and len(q.split()) <= 7 and bool(FOLLOWUP.search(q)) and not kb.lookup(q)
    topic = (prev_user[-1] + " " + q) if followup else q

    direct = kb.lookup(prev_user[-1] if followup else q)
    ranked = kb.search(topic, k=5)
    hits: list[dict] = list(direct)
    seen = {h["id"] for h in hits}
    top_score = ranked[0][1] if ranked else 0.0
    for s, _ in ranked:
        if s["id"] not in seen:
            hits.append(s)
            seen.add(s["id"])

    if not hits or (not direct and top_score < MIN_SCORE):
        return {
            "answer": "I could not find that in my current law database. I cover the IPC, CrPC, CPC, Evidence Act, IT Act, Consumer Protection Act, cheque bounce, family, property, contract and a few constitutional provisions. Try rephrasing with a section number or a topic, such as 'cheating', 'bail' or 'refund'.",
            "sources": [], "mode": "not_found", "suggestions": SUGGESTIONS[:4], "disclaimer": DISCLAIMER,
        }

    llm_text = _llm_answer(q, hits, history)
    answer = llm_text or _retrieval_answer(q, hits)
    follow = []
    if WANTS_PROCEDURE.search(q) is None and hits[0]["category"] in {"Criminal", "Cyber"}:
        follow.append("What should I do if I am a victim of this offence?")
    for rid in hits[0].get("related", [])[:2]:
        r = kb.by_id[rid]
        follow.append(f"Explain {r['act']} section {r['section']}")
    return {
        "answer": answer,
        "sources": [kb.public(h) for h in hits[:4]],
        "mode": "llm+retrieval" if llm_text else "retrieval",
        "suggestions": follow[:3],
        "disclaimer": DISCLAIMER,
    }
