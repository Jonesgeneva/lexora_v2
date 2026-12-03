"""Law knowledge base + search.

How search works (easy to explain in a viva):
1. Every law section is turned into one text blob (title + meaning + keywords + example).
2. TF-IDF turns each blob into a vector of word weights.
3. A user question is turned into a vector the same way, and cosine similarity
   ranks the sections. No internet or GPU needed.
4. If the question mentions "section 420 IPC" (or a BNS number), we do an exact
   lookup first, because an exact match is always better than a similarity guess.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# words that tell us which Act the user is talking about
ACT_ALIASES = {
    "IPC": r"\bipc\b|indian penal code",
    "CrPC": r"\bcrpc\b|\bcr\.?p\.?c\b|criminal procedure",
    "CPC": r"\bcpc\b|civil procedure",
    "EA": r"evidence act|\bbsa\b|\bevidence\b",
    "IT": r"\bit act\b|information technology",
    "CPA": r"consumer protection|\bcpa\b",
    "NI": r"negotiable instrument|\bni act\b",
    "CONST": r"constitution|\barticle\b",
    "RTI": r"\brti\b|right to information",
    "DV": r"domestic violence act|\bpwdva\b",
    "DP": r"dowry prohibition",
    "GRA": r"gratuity act",
    "TPA": r"transfer of property",
    "RA": r"registration act",
    "ICA": r"contract act",
}
NEW_CODE_ALIASES = {"BNS": r"\bbns\b|bharatiya nyaya", "BNSS": r"\bbnss\b|bharatiya nagarik", "BSA": r"\bbsa\b|bharatiya sakshya"}

REF_TOKEN = re.compile(r"\d+[a-z]?(?:\(\w+\))?", re.I)
REF_PATTERN = re.compile(
    r"(?:\bsections?\b|\bsec\b\.?|\bs\.|\bu/s\b|\barticle\b|\bart\b\.?)\s*"
    r"(\d+[a-z]?(?:\(\w+\))?(?:\s*(?:,|/|and|&|or)\s*\d+[a-z]?(?:\(\w+\))?)*)",
    re.I,
)
# "420 IPC", "103 BNS"
REF_AFTER_ACT = re.compile(r"\b(\d+[a-z]?(?:\(\w+\))?)\s*(?:of\s+)?(?:the\s+)?(ipc|crpc|cpc|bns|bnss|bsa|rti)\b", re.I)
# "BNS 103", "IPC s. 420"
REF_BEFORE_ACT = re.compile(r"\b(?:ipc|crpc|cpc|bns|bnss|bsa)\s*(?:sections?|sec\b\.?|s\.)?\s*(\d+[a-z]?(?:\(\w+\))?)", re.I)


def _tokens(text: str) -> set[str]:
    """'2(7)' gives {'2(7)', '2'} so that 'section 2' and 'section 2(7)' both match."""
    out: set[str] = set()
    for t in REF_TOKEN.findall(text or ""):
        t = t.lower().replace(" ", "")
        out.add(t)
        out.add(re.match(r"\d+[a-z]?", t).group(0))
    return out


class KnowledgeBase:
    def __init__(self) -> None:
        raw = json.loads((DATA_DIR / "laws.json").read_text(encoding="utf-8"))
        self.acts: dict[str, str] = raw["acts"]
        self.sections: list[dict] = raw["sections"]
        self.by_id = {s["id"]: s for s in self.sections}
        self.glossary: list[dict] = json.loads((DATA_DIR / "glossary.json").read_text(encoding="utf-8"))

        for s in self.sections:
            s["act_name"] = self.acts[s["act"]]
            s["_tokens"] = _tokens(s["section"])
            s["_new_tokens"] = _tokens(s.get("new_code", ""))

        docs = [self._document(s) for s in self.sections]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        self.matrix = self.vectorizer.fit_transform(docs)

    # -- helpers ---------------------------------------------------------
    @staticmethod
    def _document(s: dict) -> str:
        # title and keywords are repeated so they weigh more than the long meaning text
        return " ".join(
            [s["title"], s["title"], s["keywords"], s["keywords"], s["meaning"], s["example"], s["act"], s["category"]]
        )

    @staticmethod
    def public(s: dict, score: float | None = None) -> dict:
        out = {k: v for k, v in s.items() if not k.startswith("_")}
        if score is not None:
            out["score"] = round(float(score), 3)
        return out

    def stats(self) -> dict:
        counts: dict[str, int] = {}
        for s in self.sections:
            counts[s["act"]] = counts.get(s["act"], 0) + 1
        return {
            "sections": len(self.sections),
            "acts": len(self.acts),
            "glossary_terms": len(self.glossary),
            "by_act": [{"code": c, "name": self.acts[c], "count": n} for c, n in counts.items()],
        }

    # -- exact lookup ----------------------------------------------------
    def detect_act(self, text: str) -> str | None:
        t = text.lower()
        for code, pat in ACT_ALIASES.items():
            if code == "EA" and not re.search(r"evidence act|\bbsa\b", t):
                continue  # plain word "evidence" is too common to count as an Act name
            if re.search(pat, t):
                return code
        return None

    def detect_new_code(self, text: str) -> str | None:
        t = text.lower()
        for code, pat in NEW_CODE_ALIASES.items():
            if re.search(pat, t):
                return code
        return None

    def references_in(self, text: str) -> list[str]:
        refs: list[str] = []
        for m in REF_PATTERN.finditer(text):
            refs += [t.lower() for t in REF_TOKEN.findall(m.group(1))]
        for m in REF_AFTER_ACT.finditer(text):
            refs.append(m.group(1).lower())
        for m in REF_BEFORE_ACT.finditer(text):
            refs.append(m.group(1).lower())
        seen, out = set(), []
        for r in refs:
            if r not in seen:
                seen.add(r)
                out.append(r)
        return out

    def lookup(self, text: str, act_hint: str | None = None) -> list[dict]:
        """Find sections that the text names directly, e.g. 'section 302 IPC'."""
        refs = self.references_in(text)
        if not refs:
            return []
        act = act_hint or self.detect_act(text)
        new_code = self.detect_new_code(text)
        found: list[dict] = []
        for s in self.sections:
            if new_code:
                hit = bool(s["_new_tokens"] & set(refs)) and bool(re.search(rf"\b{new_code}\b", s.get("new_code", "")))
            else:
                hit = bool(s["_tokens"] & set(refs)) and (act is None or s["act"] == act)
            if hit:
                found.append(s)
        return found[:4]

    # -- semantic search -------------------------------------------------
    def search(self, query: str, k: int = 5, act: str | None = None, category: str | None = None) -> list[tuple[dict, float]]:
        if not query.strip():
            return []
        qv = self.vectorizer.transform([query])
        scores = linear_kernel(qv, self.matrix).ravel()
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        out = []
        for i in ranked:
            s = self.sections[i]
            if act and s["act"] != act:
                continue
            if category and s["category"] != category:
                continue
            if scores[i] <= 0:
                break
            out.append((s, float(scores[i])))
            if len(out) >= k:
                break
        return out

    def browse(self, q: str = "", act: str | None = None, category: str | None = None) -> list[dict]:
        if q.strip():
            direct = self.lookup(q, act)
            pairs = [(s, 1.0) for s in direct]
            seen = {s["id"] for s in direct}
            for s, sc in self.search(q, k=40, act=act, category=category):
                if s["id"] not in seen and sc >= 0.04:
                    pairs.append((s, sc))
            return [self.public(s, sc) for s, sc in pairs]
        items = [s for s in self.sections if (not act or s["act"] == act) and (not category or s["category"] == category)]
        return [self.public(s) for s in items]

    def categories(self) -> list[str]:
        return sorted({s["category"] for s in self.sections})


kb = KnowledgeBase()
