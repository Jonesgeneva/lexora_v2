"""Document analyzer.

Pipeline: extract text -> detect document type -> split into clauses ->
check an expected-clause checklist -> flag risky wording -> pull out key facts
(parties, dates, amounts) -> extractive summary -> link to relevant laws.

Everything here is rule based, so every result can be explained: a clause is
"present" because one of its keyword patterns matched, and "missing" because none did.
"""
from __future__ import annotations

import io
import re

from sklearn.feature_extraction.text import TfidfVectorizer

from .knowledge import kb

# ---------------------------------------------------------------- text extraction


def extract_text(filename: str, data: bytes) -> str:
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
        if len(text.strip()) < 30:
            text = _ocr_pdf(data)
        return text
    if name.endswith(".docx"):
        from docx import Document

        doc = Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)
    if name.endswith((".txt", ".md", "")):
        return data.decode("utf-8", errors="ignore")
    raise ValueError("Unsupported file type. Please upload a .pdf, .docx or .txt file.")


def _ocr_pdf(data: bytes) -> str:
    """Optional OCR for scanned PDFs (needs pytesseract + pdf2image + Tesseract installed)."""
    try:
        import pytesseract
        from pdf2image import convert_from_bytes

        pages = convert_from_bytes(data, dpi=200)
        return "\n".join(pytesseract.image_to_string(p) for p in pages)
    except Exception:
        raise ValueError(
            "This PDF looks scanned (no selectable text). Install Tesseract OCR, or paste the text instead."
        )


def clean(text: str) -> str:
    text = text.replace("\r", "\n").replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ---------------------------------------------------------------- document types

DOC_TYPES = {
    "rental_agreement": ("Rental / Lease Agreement", ["landlord", "tenant", "rent", "lessor", "lessee", "premises", "security deposit", "tenancy"]),
    "employment_contract": ("Employment Contract", ["employee", "employer", "salary", "designation", "probation", "appointment", "employment", "ctc"]),
    "nda": ("Non-Disclosure Agreement", ["confidential information", "non-disclosure", "disclosing party", "receiving party", "nda"]),
    "legal_notice": ("Legal Notice", ["legal notice", "my client", "under instructions", "failing which", "hereby call upon", "demand notice", "notice is hereby"]),
    "fir": ("FIR / Police Complaint", ["fir", "first information report", "police station", "informant", "complainant", "accused", "cognizable"]),
    "sale_agreement": ("Sale / Purchase Agreement", ["sale deed", "agreement to sell", "vendor", "purchaser", "vendee", "seller", "buyer", "sale consideration"]),
    "general": ("General Agreement", []),
}


def detect_type(text: str) -> tuple[str, float]:
    t = text.lower()
    scores = {k: sum(1 for w in v[1] if w in t) for k, v in DOC_TYPES.items() if k != "general"}
    best = max(scores, key=scores.get)
    if scores[best] < 2:
        return "general", 0.3
    total = sum(scores.values()) or 1
    return best, round(scores[best] / total, 2)


# ---------------------------------------------------------------- clause checklists
# (key, label, [regex patterns], importance, why it matters, suggestion)
C = lambda *a: a  # noqa: E731

GOVERNING = C("governing_law", "Governing law", [r"governed by", r"laws of india", r"governing law"], "medium",
              "Says which country's law applies if there is a dispute.", "Add: 'This agreement is governed by the laws of India.'")
DISPUTE = C("dispute", "Dispute resolution / jurisdiction", [r"arbitrat", r"jurisdiction", r"courts? (at|of|in)", r"mediation"], "medium",
            "Tells the parties where and how disputes will be settled, which saves time and cost.", "Add an arbitration or court jurisdiction clause naming the city.")
SIGN = C("signatures", "Signatures / witnesses", [r"signature", r"signed", r"witness", r"in witness whereof", r"sign"], "medium",
         "An unsigned agreement is hard to prove.", "Add signature blocks for all parties and two witnesses.")

CHECKLISTS = {
    "rental_agreement": [
        C("parties", "Names of landlord and tenant", [r"landlord", r"lessor"], "high", "Identifies who is bound by the agreement.", "Name both parties with addresses and ID details."),
        C("property", "Description of the property", [r"property", r"premises", r"house", r"flat", r"apartment"], "high", "Shows exactly what is being rented.", "Give full address, floor and area."),
        C("rent", "Rent amount and due date", [r"monthly rent", r"rent (shall|is|of)", r"rs\.?\s*[\d,]+", r"₹\s*[\d,]+", r"inr"], "high", "The core financial term.", "State the amount, due date and payment mode."),
        C("deposit", "Security deposit and refund terms", [r"security deposit", r"deposit"], "high", "Deposits are the most common source of rental disputes.", "State the amount and when it will be refunded after vacating."),
        C("duration", "Duration of tenancy", [r"\b\d+\s*(months?|years?)\b", r"term of", r"period of", r"commenc"], "high", "Without a term, the tenancy is treated as month-to-month.", "Add start date, end date and renewal terms."),
        C("notice", "Notice period for termination", [r"notice", r"terminat"], "high", "Controls how either side can exit.", "Add a notice period (for example 1 or 2 months)."),
        C("lockin", "Lock-in period", [r"lock-?in"], "low", "Prevents sudden exits within an initial period.", "Optional: add a lock-in of 3 to 6 months."),
        C("sublet", "Subletting restriction", [r"sublet", r"sub-let", r"assign"], "medium", "Stops the tenant from handing over the property to others.", "Add: 'Tenant shall not sublet without written consent.'"),
        C("maintenance", "Maintenance, repairs and utilities", [r"maintenance", r"repair", r"electricity", r"water", r"utilit"], "medium", "Clarifies who pays for what.", "Say who pays maintenance, electricity, water and minor repairs."),
        C("registration", "Registration / stamp duty", [r"regist", r"stamp"], "medium", "Leases above 11 months must be registered. Stamp duty makes it admissible as evidence.", "Mention stamp duty and, if over 11 months, registration."),
        DISPUTE, GOVERNING, SIGN,
    ],
    "employment_contract": [
        C("parties", "Employer and employee details", [r"employer", r"company"], "high", "Identifies the parties.", "Name the company and employee."),
        C("role", "Job title and duties", [r"designation", r"position", r"role", r"job title", r"appointed as"], "high", "Defines what the employee is hired to do.", "State designation, reporting manager and key duties."),
        C("salary", "Salary / compensation", [r"salary", r"ctc", r"compensation", r"remuneration", r"per month", r"per annum", r"lpa"], "high", "The main financial term.", "State gross salary, components and payment date."),
        C("probation", "Probation period", [r"probation"], "medium", "Sets the evaluation period and its notice rules.", "State probation length and conditions for confirmation."),
        C("notice", "Notice period", [r"notice period", r"notice of", r"notice"], "high", "Defines how either side can end the job.", "State the notice period for both parties."),
        C("termination", "Termination conditions", [r"terminat", r"dismiss"], "high", "Defines grounds and process for termination.", "List grounds and the process (warning, inquiry, notice)."),
        C("confidentiality", "Confidentiality", [r"confidential", r"non-?disclosure", r"trade secret"], "medium", "Protects company information.", "Add a confidentiality clause covering data and trade secrets."),
        C("hours", "Working hours", [r"working hours", r"work hours", r"hours of work", r"timings", r"shift"], "medium", "Avoids disputes about overtime and schedule.", "State daily or weekly hours and weekly off."),
        C("leave", "Leave policy", [r"leave", r"vacation", r"holiday"], "medium", "States entitlement to paid and sick leave.", "State annual, casual and sick leave."),
        C("ip", "Ownership of work / IP", [r"intellectual property", r"work product", r"copyright", r"\bip\b"], "low", "Says the employer owns work created in the job.", "Add an IP assignment clause."),
        C("benefits", "PF / gratuity / benefits", [r"provident fund", r"\bpf\b", r"gratuity", r"esi", r"insurance", r"bonus"], "low", "Statutory benefits employees are entitled to.", "Mention PF, gratuity and any insurance or bonus."),
        DISPUTE, GOVERNING, SIGN,
    ],
    "nda": [
        C("definition", "Definition of confidential information", [r"confidential information", r"means"], "high", "Without a clear definition the NDA is hard to enforce.", "Define what counts as confidential."),
        C("obligation", "Obligation to keep information secret", [r"shall not disclose", r"keep .*confidential", r"not (to )?disclose", r"maintain .*confidential"], "high", "The core promise.", "State that information must not be shared or misused."),
        C("exclusions", "Exclusions (public information etc.)", [r"public domain", r"already known", r"exclusion", r"does not include"], "medium", "Fair NDAs exclude information that is already public.", "Add standard exclusions."),
        C("term", "Duration of the obligation", [r"\b\d+\s*(months?|years?)\b", r"period", r"term"], "high", "Says how long secrecy must last.", "State the term, for example 2 to 5 years."),
        C("return", "Return or destruction of information", [r"return", r"destr"], "medium", "Makes sure material is returned at the end.", "Add a return or destroy clause."),
        C("remedies", "Remedies for breach", [r"injunct", r"damages", r"remed", r"breach"], "medium", "States the consequences of a breach.", "Add damages or injunction rights."),
        DISPUTE, GOVERNING, SIGN,
    ],
    "legal_notice": [
        C("sender", "Sender / advocate details", [r"advocate", r"on behalf of", r"my client", r"from:"], "medium", "Shows who is sending the notice.", "Add the advocate or sender name and address."),
        C("recipient", "Recipient details", [r"\bto,?\b", r"addressed", r"noticee", r"mr\.|ms\.|mrs\."], "high", "Notice must be addressed to the right person.", "Add full name and address of the recipient."),
        C("facts", "Statement of facts", [r"that (my|the) client", r"on (or about )?\d", r"facts", r"you (had|have)"], "high", "Explains what happened and when.", "State the facts in order with dates."),
        C("demand", "Clear demand", [r"demand", r"call upon", r"you are (hereby )?required", r"pay", r"refund", r"vacate"], "high", "A notice needs a clear demand.", "State exactly what you want, for example the amount or action."),
        C("deadline", "Time limit to comply", [r"within\s+\d+\s*(days|working days)", r"\d+\s*days", r"within"], "high", "Gives the other side time to respond. Usually 15 to 30 days.", "State a deadline such as 15 days from receipt."),
        C("consequence", "Consequences of non-compliance", [r"failing which", r"legal action", r"proceedings", r"civil and criminal", r"at your (own )?risk"], "high", "Warns that court action will follow.", "Add: 'Failing which, legal proceedings will be initiated at your risk and cost.'"),
        C("reserve", "Reservation of rights", [r"reserve", r"without prejudice"], "low", "Keeps other legal options open.", "Add a reservation of rights."),
        SIGN,
    ],
    "fir": [
        C("informant", "Informant / complainant details", [r"informant", r"complainant", r"name of"], "high", "Identifies who reported the incident.", "Add name, address and contact."),
        C("datetime", "Date and time of the incident", [r"\b\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\b", r"\bdate\b", r"\btime\b", r"\bon\b"], "high", "Needed to place the incident in time.", "State date and approximate time of the incident."),
        C("place", "Place of the incident", [r"place", r"located", r"police station", r"near", r"at "], "high", "Decides which police station has jurisdiction.", "Give the exact location."),
        C("accused", "Description of the accused", [r"accused", r"unknown", r"suspect", r"person named"], "high", "Helps police identify the offender.", "Give the name or description of the accused."),
        C("narration", "Narration of the incident", [r"stated that", r"narrat", r"incident", r"complain"], "high", "A clear sequence of events.", "Describe what happened in order, in your own words."),
        C("sections", "Sections of law invoked", [r"section\s*\d+", r"\bipc\b", r"\bbns\b"], "medium", "Shows the offence alleged.", "The police add sections after review. Mention the offence."),
        C("witness", "Witnesses", [r"witness", r"eyewitness", r"present at the spot"], "medium", "Corroborates your account.", "List the people who saw the incident."),
        C("loss", "Loss or injury", [r"injur", r"loss", r"damage", r"stolen", r"amount"], "medium", "Records the harm suffered.", "Describe the injury, damage or value of property."),
        SIGN,
    ],
    "sale_agreement": [
        C("parties", "Seller and buyer details", [r"seller", r"vendor", r"purchaser", r"buyer"], "high", "Identifies the parties.", "Name both parties with ID and address."),
        C("property", "Property description", [r"property", r"plot", r"survey no", r"flat", r"schedule"], "high", "Identifies what is being sold.", "Include survey number, boundaries and area."),
        C("price", "Sale price", [r"sale consideration", r"price", r"rs\.?\s*[\d,]+", r"₹\s*[\d,]+"], "high", "The core financial term.", "State the total price."),
        C("payment", "Payment schedule / advance", [r"advance", r"earnest", r"installment", r"balance"], "high", "Clarifies when money is paid.", "State advance, balance and due dates."),
        C("possession", "Possession date", [r"possession"], "high", "Says when the buyer gets the property.", "State the date of handing over possession."),
        C("title", "Title and no-encumbrance warranty", [r"clear title", r"encumbrance", r"free from", r"title"], "high", "Protects the buyer from hidden claims or loans.", "Add a warranty that the property is free from encumbrances."),
        C("default", "Consequences of default", [r"default", r"forfeit", r"refund", r"breach"], "medium", "States what happens if someone backs out.", "Add the penalty or refund terms."),
        C("registration", "Registration and stamp duty", [r"regist", r"stamp"], "high", "A sale of property is valid only if registered.", "Mention who bears stamp duty and registration costs."),
        DISPUTE, GOVERNING, SIGN,
    ],
    "general": [
        C("parties", "Parties named", [r"between", r"party", r"parties"], "high", "Identifies who is bound.", "Name each party."),
        C("date", "Date of agreement", [r"\b\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\b", r"dated", r"made on", r"\b\d{1,2}(st|nd|rd|th)?\s+(january|february|march|april|may|june|july|august|september|october|november|december)\b"], "medium", "Gives the agreement a start date.", "Add the date."),
        C("scope", "Scope / obligations", [r"shall", r"agree"], "high", "What each side must do.", "List obligations."),
        C("payment", "Payment terms", [r"payment", r"fees?", r"consideration", r"rs\.?\s*[\d,]+", r"₹\s*[\d,]+"], "medium", "States amounts and due dates.", "Add amounts and payment dates."),
        C("term", "Term and termination", [r"terminat", r"term of", r"period of"], "high", "Defines how long it lasts and how it ends.", "Add duration and termination rules."),
        C("confidential", "Confidentiality", [r"confidential"], "low", "Protects sensitive information.", "Add if sensitive data is involved."),
        C("force", "Force majeure", [r"force majeure", r"act of god"], "low", "Excuses delays from events beyond control.", "Add a force majeure clause."),
        DISPUTE, GOVERNING, SIGN,
    ],
}

# ---------------------------------------------------------------- risky wording
RISKS = [
    (r"non-?compete|not to (join|work for|engage with) (any )?(competitor|similar)", "Non-compete restriction", "high",
     "Post-employment non-competes are generally not enforceable in India (Indian Contract Act s.27), but may still be used to pressure you. Read the scope and duration."),
    (r"sole discretion|absolute discretion|at (its|his|her) discretion", "One-sided discretion", "medium", "One party can decide alone. Check whether the other party gets any protection."),
    (r"without (any )?(prior )?notice|immediate(ly)? terminat", "Termination without notice", "high", "Allows termination with no notice period. This may be unfair, and conflicts with notice norms in many contracts."),
    (r"forfeit|non-?refundable", "Forfeiture / non-refundable amount", "medium", "Money may be lost on breach. Courts only allow reasonable compensation (ICA s.74)."),
    (r"penalt(y|ies)|liquidated damages|bond", "Penalty or bond", "medium", "Check whether the amount is reasonable. Courts can reduce excessive penalties."),
    (r"indemnif", "Indemnity clause", "medium", "You may have to cover the other party's losses. Check for caps and exceptions."),
    (r"irrevocable|perpetual", "Irrevocable or perpetual terms", "medium", "The commitment cannot be cancelled or lasts forever. Be sure you want this."),
    (r"auto(matic(ally)?)?[- ]renew", "Automatic renewal", "low", "The contract renews unless you cancel in time. Note the cancellation deadline."),
    (r"waive|waiver of", "Waiver of rights", "medium", "You may be giving up legal rights."),
    (r"lock-?in", "Lock-in period", "low", "You cannot exit early without penalty. Check the length."),
    (r"as is|where is", "'As is' condition", "low", "No promise on condition. Inspect carefully before signing."),
]

# ---------------------------------------------------------------- key facts
DATE_RE = re.compile(
    r"\b(\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December),?\s+\d{4})\b",
    re.I,
)
MONEY_RE = re.compile(r"((?:Rs\.?|INR|₹)\s*[\d,]+(?:\.\d+)?(?:\s*(?:lakh|lakhs|crore|crores))?(?:\s*/-)?)", re.I)
DURATION_RE = re.compile(r"\b(\d+\s*(?:day|days|week|weeks|month|months|year|years))\b", re.I)
PARTY_RE = re.compile(r"\b(Landlord|Lessor|Tenant|Lessee|Employer|Employee|Seller|Vendor|Buyer|Purchaser|Informant|Complainant|Accused|Disclosing Party|Receiving Party)\s*[:\-]\s*([^\n]{2,80})", re.I)


def key_facts(text: str) -> dict:
    def uniq(items, limit=8):
        seen, out = set(), []
        for i in items:
            k = i.strip().lower()
            if k not in seen:
                seen.add(k)
                out.append(i.strip())
        return out[:limit]

    return {
        "parties": [{"role": r.title(), "name": n.strip(" .,")} for r, n in PARTY_RE.findall(text)][:6],
        "dates": uniq(DATE_RE.findall(text)),
        "amounts": uniq(MONEY_RE.findall(text)),
        "durations": uniq(DURATION_RE.findall(text)),
    }


# ---------------------------------------------------------------- clause splitting
CLAUSE_START = re.compile(r"^\s*(\d+[\.\)]|\([a-z0-9]{1,3}\)|[IVX]+\.)\s+(.*)")
HEADING = re.compile(r"^[A-Z][A-Za-z &/\-]{2,45}:\s*$")
TOPICS = [
    ("Rent / payment", r"rent|salary|payment|fee|amount|rs\.|₹"),
    ("Termination / notice", r"terminat|notice|expire"),
    ("Deposit", r"deposit"),
    ("Subletting", r"sublet|assign"),
    ("Confidentiality", r"confidential"),
    ("Liability / damages", r"damage|liab|indemn|penalt"),
    ("Governing law / disputes", r"govern|jurisdiction|arbitrat|dispute"),
    ("Leave / hours", r"leave|working hours"),
]


def split_clauses(text: str) -> list[dict]:
    clauses, current = [], None
    for line in text.split("\n"):
        if not line.strip():
            continue
        m = CLAUSE_START.match(line)
        if m:
            if current:
                clauses.append(current)
            current = {"no": m.group(1).strip(".) "), "text": m.group(2).strip()}
        elif HEADING.match(line.strip()):
            if current:
                clauses.append(current)
            current = {"no": "", "text": line.strip().rstrip(":")}
        elif current:
            current["text"] += " " + line.strip()
        else:
            current = {"no": "", "text": line.strip()}
    if current:
        clauses.append(current)
    for c in clauses:
        c["topic"] = next((name for name, pat in TOPICS if re.search(pat, c["text"], re.I)), "General")
    return clauses[:80]


# ---------------------------------------------------------------- summary
def summarize(text: str, n: int = 4) -> str:
    # protect abbreviations such as "Rs. 15,000" and "Mr. Ramesh" from being split into sentences
    protected = re.sub(r"\b(Rs|Mr|Mrs|Ms|Dr|No|Sec|Smt|Shri|St|vs|v)\.", lambda m: m.group(1) + "\u2024", text)
    sents = [s.replace("\u2024", ".").strip() for s in re.split(r"(?<=[.!?])\s+|\n+", protected) if len(s.split()) >= 5]
    if len(sents) <= n:
        return " ".join(sents)
    vec = TfidfVectorizer(stop_words="english")
    try:
        m = vec.fit_transform(sents)
    except ValueError:
        return " ".join(sents[:n])
    scores = m.sum(axis=1).A1 / [max(len(s.split()), 1) ** 0.5 for s in sents]
    top = sorted(sorted(range(len(sents)), key=lambda i: scores[i], reverse=True)[:n])
    return " ".join(sents[i] for i in top)


# ---------------------------------------------------------------- law links
TYPE_QUERY = {
    "rental_agreement": "tenant landlord notice eviction lease registration",
    "employment_contract": "employment contract non-compete notice gratuity breach",
    "nda": "confidentiality breach contract damages",
    "legal_notice": "legal notice breach contract cheque recovery",
    "fir": "fir police complaint arrest",
    "sale_agreement": "registration sale deed property stamp duty contract",
    "general": "valid contract breach compensation",
}
TYPE_ACTS = {
    "rental_agreement": {"TPA", "RA", "ICA"}, "employment_contract": {"ICA", "GRA"}, "nda": {"ICA", "IT"},
    "legal_notice": {"ICA", "NI", "CPA", "CPC"}, "fir": {"CrPC", "IPC", "EA", "CONST"},
    "sale_agreement": {"RA", "TPA", "ICA"}, "general": {"ICA"},
}
SECTION_MENTION = re.compile(r"(?:sections?|u/s|ss\.?)\s*((?:\d+[A-Za-z]?(?:\s*(?:,|/|and|&)\s*)?)+)", re.I)


def related_laws(text: str, doc_type: str) -> tuple[list[dict], list[dict]]:
    mentioned: list[dict] = []
    for m in SECTION_MENTION.finditer(text):
        window = text[m.start(): m.end() + 40]
        act = kb.detect_act(window) or ("IPC" if doc_type == "fir" else None)
        for s in kb.lookup("section " + m.group(1), act):
            if s["id"] not in {x["id"] for x in mentioned}:
                mentioned.append(s)
    allowed = TYPE_ACTS.get(doc_type)
    suggested = [s for s, _ in kb.search(TYPE_QUERY.get(doc_type, ""), k=20) if not allowed or s["act"] in allowed][:4]
    ids = {s["id"] for s in mentioned}
    return [kb.public(s) for s in mentioned[:6]], [kb.public(s) for s in suggested if s["id"] not in ids][:4]


# ---------------------------------------------------------------- main entry
def analyze(text: str, forced_type: str | None = None) -> dict:
    text = clean(text)
    if len(text.split()) < 15:
        raise ValueError("The document is too short to analyse. Please provide at least a few sentences.")
    if len(text) > 120_000:
        text = text[:120_000]

    doc_type, confidence = (forced_type, 1.0) if forced_type in DOC_TYPES else detect_type(text)
    low = text.lower()

    found, missing = [], []
    weights = {"high": 3, "medium": 2, "low": 1}
    got = total = 0
    for key, label, patterns, importance, why, suggestion in CHECKLISTS[doc_type]:
        total += weights[importance]
        if any(re.search(p, low, re.I) for p in patterns):
            found.append({"key": key, "label": label, "importance": importance})
            got += weights[importance]
        else:
            missing.append({"key": key, "label": label, "importance": importance, "why": why, "suggestion": suggestion})
    missing.sort(key=lambda m: -weights[m["importance"]])

    risks = [
        {"label": label, "severity": sev, "explanation": expl, "excerpt": _excerpt(text, pat)}
        for pat, label, sev, expl in RISKS
        if re.search(pat, low, re.I)
    ]
    risks.sort(key=lambda r: {"high": 0, "medium": 1, "low": 2}[r["severity"]])

    mentioned, suggested = related_laws(text, doc_type)
    return {
        "doc_type": doc_type,
        "doc_type_label": DOC_TYPES[doc_type][0],
        "confidence": confidence,
        "word_count": len(text.split()),
        "summary": summarize(text),
        "key_facts": key_facts(text),
        "clauses": split_clauses(text),
        "coverage_score": round(100 * got / total) if total else 0,
        "clauses_found": found,
        "clauses_missing": missing,
        "risks": risks,
        "laws_mentioned": mentioned,
        "laws_suggested": suggested,
        "disclaimer": "Automated rule-based review for learning and first-pass checking. It is not a substitute for a lawyer's review.",
    }


def _excerpt(text: str, pat: str) -> str:
    m = re.search(pat, text, re.I)
    if not m:
        return ""
    a, b = max(0, m.start() - 60), min(len(text), m.end() + 80)
    return ("…" if a else "") + text[a:b].replace("\n", " ").strip() + ("…" if b < len(text) else "")
