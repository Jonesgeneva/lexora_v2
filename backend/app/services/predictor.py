"""Case Insight (explainable case-strength estimator).

IMPORTANT: this is NOT a trained court-outcome model. The old version trained a
classifier on a handful of hand-written examples, which cannot produce honest
probabilities. This version is a transparent scoring model:

  strength = 50 + sum(weights of the factors found in the story), clipped to 5..95

Every factor has a weight and a plain-English reason, so the result can be
explained line by line. Weights are judgement-based and meant for learning and
for showing people which facts and documents matter. They are not statistics.
"""
from __future__ import annotations

import re

from .knowledge import kb

# ---- case-type detection ------------------------------------------------
TYPE_WORDS = {
    "employment": r"terminat|employer|employee|salary|notice period|resign|fired|appointment letter|\bhr\b|payslip|dismiss|company",
    "criminal": r"police|\bfir\b|arrest|accused|murder|theft|stolen|assault|robbery|hurt|threat|stabbed|kidnap|beat|attack|charge sheet",
    "consumer": r"product|refund|warranty|defective|seller|purchased|bought|replacement|delivery|invoice|consumer|insurance claim|builder|flat possession",
    "cheque_bounce": r"cheque|check bounce|bounced|dishonou?r|insufficient funds|section 138|\b138\b",
    "property": r"landlord|tenant|\brent\b|property|possession|evict|lease|plot|sale deed|encroach|boundary|vacate",
    "family": r"wife|husband|dowry|divorce|maintenance|custody|marriage|in-laws|domestic violence|alimony",
    "cyber": r"online fraud|\botp\b|hacked|phishing|\bupi\b|cyber|social media|scam|password|fake profile|morphed|ransomware",
}
TYPE_LABEL = {
    "employment": "Employment dispute", "criminal": "Criminal matter", "consumer": "Consumer complaint",
    "cheque_bounce": "Cheque bounce (Sec 138 NI Act)", "property": "Property / tenancy dispute",
    "family": "Family / matrimonial matter", "cyber": "Cyber crime / online fraud", "general": "General dispute",
}
TYPE_ACTS = {
    "employment": {"ICA", "GRA"}, "criminal": {"IPC", "CrPC", "EA", "CONST"}, "consumer": {"CPA", "ICA"},
    "cheque_bounce": {"NI", "ICA"}, "property": {"TPA", "RA", "ICA"}, "family": {"IPC", "DV", "DP", "CrPC"},
    "cyber": {"IT", "IPC", "EA"}, "general": None,
}
TYPE_LAW_QUERY = {
    "employment": "employment contract notice gratuity non-compete breach", "criminal": "fir police arrest bail offence",
    "consumer": "consumer complaint refund deficiency service", "cheque_bounce": "cheque dishonour legal notice 138",
    "property": "tenant landlord notice eviction lease registration", "family": "maintenance dowry cruelty domestic violence",
    "cyber": "online fraud hacking identity theft electronic evidence", "general": "contract breach compensation burden of proof",
}

# ---- factors: (key, label, regex, weight, why) ---- weights are from the claimant's side
F = lambda *a: a  # noqa: E731

COMMON = [
    F("docs", "Documents available (agreement, bills, letters)", r"agreement|contract|invoice|receipt|bill|letter|document|proof|certificate|bank statement|payslip", 7, "Written proof is the strongest kind of evidence (burden of proof, Evidence Act s.101)."),
    F("witness", "Witnesses available", r"witness|saw it|eyewitness|present there|colleague saw", 6, "Independent witnesses support your version."),
    F("messages", "Messages / emails / recordings", r"whatsapp|email|e-mail|message|chat|screenshot|recording|call record", 6, "Electronic records help, but need a Section 65B certificate to be admissible."),
    F("delay", "Long delay before acting", r"after (a |one |two |three |\d+ )?(year|years)|long time ago|years ago|delay", -8, "Delay weakens credibility and may cross the limitation period."),
    F("no_proof", "No written proof", r"no proof|no document|no evidence|verbal(ly)?|oral(ly)? (agreement|promise)|nothing in writing|no receipt|no bill|no written", -9, "Without proof, a claim becomes your word against theirs."),
]

FACTORS = {
    "employment": [
        F("no_notice", "Terminated without notice", r"without (any |prior )?notice|no notice|terminated (suddenly|immediately)", 12, "Most contracts require a notice period or pay in lieu of notice."),
        F("no_reason", "No reason or show-cause given", r"no (reason|explanation|show[- ]cause|warning|inquiry)|without (any )?(reason|explanation|inquiry)", 10, "Natural justice requires an opportunity to be heard before dismissal."),
        F("unpaid", "Salary or dues unpaid", r"unpaid|not paid|salary (pending|due)|dues|withheld|full and final", 10, "Unpaid wages are a clear, provable claim."),
        F("appointment", "Written appointment letter / contract", r"appointment letter|offer letter|employment contract|signed contract", 8, "Shows the agreed terms."),
        F("complied", "You served the notice period / performed well", r"served (the )?notice|completed (the )?notice|good performance|appraisal|promot|rated", 6, "Shows you complied with your obligations."),
        F("discrimination", "Discrimination or harassment alleged", r"harass|discriminat|pregnan|maternity|retaliat|whistle", 7, "Termination linked to harassment or discrimination is harder to defend."),
        F("misconduct", "Misconduct or absence alleged", r"misconduct|absent|absconded|abandon|fraud by me|insubordinat|theft by me|without (leave|informing)", -12, "Proven misconduct can justify termination."),
        F("resigned", "You resigned voluntarily", r"i resigned|resigned (voluntarily|on my own)|submitted (my )?resignation", -10, "Voluntary resignation weakens a wrongful termination claim."),
        F("probation", "Terminated during probation", r"probation", -6, "Probationers usually have fewer protections."),
        F("breach", "You breached confidentiality or non-compete", r"breach(ed)? (of )?(confidential|non-compete)|joined (a )?competitor|shared (company )?data", -8, "Your breach gives the employer a counter-claim."),
    ],
    "criminal": [
        F("eyewitness", "Eyewitness available", r"eyewitness|witness(es)? (saw|present)|saw (the|him|them)", 12, "Eyewitness evidence is central in criminal trials."),
        F("medical", "Medical report / injuries documented", r"medical|injur|hospital|mlc|doctor|wound", 10, "A medico-legal report supports claims of injury."),
        F("cctv", "CCTV or video evidence", r"cctv|video|footage|camera", 10, "Direct recorded evidence (needs Section 65B certificate)."),
        F("recovery", "Recovery of weapon / stolen goods", r"recover(y|ed)|seized|found with|weapon (was )?(found|seized)", 10, "Recovery linked to the accused is strong (Evidence Act s.27)."),
        F("prompt_fir", "FIR filed promptly", r"(fir|complaint)( was)? (filed|lodged|registered) (immediately|the same day|promptly|within)", 8, "Prompt reporting reduces the chance of an invented story."),
        F("forensic", "Forensic / DNA / fingerprint evidence", r"forensic|dna|fingerprint|ballistic|post[- ]?mortem", 10, "Scientific evidence is hard to challenge."),
        F("fir_delay", "Delay in FIR", r"(fir|complaint) (was )?(filed|lodged)? ?(after|late|delayed)|delay(ed)? in (filing )?(the )?(fir|complaint)", -12, "Unexplained delay is a common ground for acquittal."),
        F("no_witness", "No independent witness", r"no witness|no one saw|nobody saw|no eyewitness", -12, "Without witnesses, the case depends on weaker evidence."),
        F("hostile", "Witness turned hostile / contradictions", r"hostile|contradict|inconsisten|changed (his|her|their) statement", -10, "Contradictions reduce reliability."),
        F("motive", "Possible false implication / old enmity", r"false(ly)? (implicat|case)|old (enmity|dispute)|property dispute|personal grudge|rivalry", -8, "Courts examine cases with prior enmity carefully."),
        F("alibi", "Accused has an alibi", r"alibi|was (somewhere else|out of (town|city)|not present)", -10, "A proven alibi can defeat the prosecution."),
    ],
    "consumer": [
        F("bill", "Invoice / receipt available", r"invoice|bill|receipt|order (id|number|confirmation)", 10, "Proof of purchase establishes that you are a consumer."),
        F("warranty", "Product under warranty", r"under warranty|warranty (is )?valid|within warranty|guarantee", 6, "A warranty gives a clear contractual right."),
        F("defect", "Defect or deficiency shown", r"defect|not working|stopped working|damaged|fake|expired|wrong product|poor service|delay(ed)? (possession|delivery)|rejected claim", 8, "A proven defect or deficiency is the basis of the claim (CPA s.2(10), 2(11))."),
        F("complained", "You complained to the seller", r"(complained|reported|emailed|called|wrote to) (the )?(seller|company|customer care|shop|store|bank|builder)|customer care|complaint (id|number)|ticket", 8, "Shows you gave the seller a chance to fix it."),
        F("notice", "Legal notice sent", r"legal notice", 5, "A notice strengthens the record."),
        F("within_time", "Within 2 years", r"last (week|month)|few (days|weeks|months)|this (month|year)|recently|(\d+) (days|weeks|months) ago", 6, "Complaints must be filed within 2 years (CPA s.69)."),
        F("refused", "Seller refused refund or repair", r"refus|denied|rejected|no response|ignored|not (replied|responded)", 6, "Refusal completes the cause of action."),
        F("photos", "Photos or videos of the defect", r"photo|picture|video|screenshot", 6, "Visual proof supports the defect."),
        F("misuse", "Damage caused by misuse", r"misuse|dropped|water damage|physical damage|tamper|opened (by|myself)|repaired by (someone|local)", -12, "Warranty and claims exclude misuse."),
        F("expired", "Warranty expired", r"warranty (has )?expired|out of warranty|after (the )?warranty", -8, "Out-of-warranty claims are harder."),
        F("time_barred", "More than 2 years passed", r"(two|three|four|five|2|3|4|5) years ago|over (two|2) years", -15, "Complaints beyond 2 years can be dismissed unless delay is excused."),
        F("commercial", "Bought for commercial / resale purpose", r"commercial|resale|for (my )?business|reseller", -12, "Commercial buyers are generally not consumers (CPA s.2(7))."),
    ],
    "cheque_bounce": [
        F("returned", "Cheque returned for insufficient funds", r"insufficient funds|funds insufficient|exceeds arrangement|dishonou?r|bounced|returned unpaid", 12, "This is the basic ingredient of an offence under Section 138."),
        F("notice30", "Demand notice sent within 30 days", r"(?:legal )?notice (?:was )?(?:sent|issued|served)|(?<!not )(?<!never )sent (?:a )?(?:legal )?notice", 14, "The notice must be sent within 30 days of the bank's return memo."),
        F("fifteen", "15 days passed without payment", r"15 days|fifteen days|no payment (was )?made|did not pay (after|despite)|still (has not|hasn't) paid", 10, "The drawer gets 15 days to pay after receiving notice."),
        F("loan_proof", "Loan agreement or acknowledgment exists", r"loan agreement|promissory|acknowledg|bank transfer|transferred|borrowed|handnote|written (record|proof)", 8, "Proves a legally enforceable debt (s.139 presumption helps you)."),
        F("signature", "Drawer admits the signature", r"admit(s|ted)? (the )?signature|signed (the )?cheque|his signature|her signature", 6, "Signature admission triggers the legal presumption."),
        F("no_notice", "No notice sent", r"no (legal )?notice|(did not|didn't|have not|haven't|not yet|never) (send|sent|issue|issued) (a |any )?(legal )?notice|not sent (a |any )?(legal )?notice", -20, "Without a timely notice the case fails."),
        F("late_notice", "Notice sent after 30 days", r"notice (was )?(sent|issued) after (30|thirty|more than)|after 30 days|late notice", -15, "A notice after 30 days is invalid."),
        F("security", "Cheque was given as security", r"as security|security cheque|blank cheque", -8, "Security cheques invite the defence that there was no debt due."),
        F("forged", "Signature disputed or forged", r"forged|signature (is )?(disputed|fake)|did not sign", -10, "Forgery is a complete defence."),
        F("repaid", "Debt already repaid", r"already (paid|repaid)|repaid|settled|paid back", -12, "Repayment defeats the claim."),
        F("stale", "Cheque presented after 3 months", r"(expired|stale|outdated) cheque|after (3|three|more than three) months", -15, "Cheques must be presented within 3 months."),
    ],
    "property": [
        F("registered", "Registered agreement or sale deed", r"registered (agreement|deed|lease)|sale deed|title deed|registered", 10, "Registered documents are strong evidence (Registration Act s.17)."),
        F("receipts", "Rent receipts / payment proof", r"rent receipt|receipts|bank transfer|paid (the )?rent", 8, "Proves the relationship and payments."),
        F("notice", "Proper written notice given", r"(written|legal|15 days|one month|two months) notice|notice (was )?(given|served|sent)", 8, "A valid notice is a precondition to eviction (TPA s.106)."),
        F("possession", "Long and documented possession", r"in possession|possession since|living here since|mutation|property tax|electricity bill", 6, "Possession and municipal records support ownership or tenancy."),
        F("unregistered", "Unregistered long-term agreement", r"unregistered|not registered|only on (plain )?paper", -6, "Unregistered leases over 1 year are weak evidence."),
        F("oral", "Only an oral arrangement", r"oral (agreement|arrangement)|verbal (agreement|arrangement)|no written agreement", -8, "Hard to prove terms without writing."),
        F("no_notice_p", "No notice given", r"no notice|without notice|did not give notice", -10, "Eviction without notice is unlawful."),
        F("dispute_title", "Title or boundary is disputed", r"title (is )?disputed|boundary dispute|multiple (claims|owners)|encroach", -6, "A disputed title requires a full civil trial."),
    ],
    "family": [
        F("medical_f", "Medical report of injuries", r"medical|injur|hospital|mlc", 8, "Proves physical harm."),
        F("police_f", "Police complaint filed", r"police complaint|fir|filed a complaint|complaint (was )?lodged", 7, "A contemporaneous complaint supports the account."),
        F("dowry_proof", "Evidence of dowry demand", r"dowry (demand|was demanded)|demanded (dowry|money|a car|cash)|demand(ed)? for (money|dowry)", 8, "Relevant under IPC 498A / Dowry Prohibition Act."),
        F("marriage_proof", "Marriage proof available", r"marriage certificate|registered marriage|wedding photos", 5, "Proves the relationship."),
        F("recordings_f", "Recordings or messages of abuse", r"recording|audio|video|whatsapp|messages", 7, "Direct proof of conduct."),
        F("only_oral", "Only oral allegations", r"only (my|her) word|no evidence|only oral|just allegations", -10, "Without support, allegations are weak."),
        F("reconcile", "Parties reconciled", r"reconcil|settled|compromise|living together again", -8, "Reconciliation can end proceedings."),
    ],
    "cyber": [
        F("screens", "Screenshots / URLs / transaction IDs saved", r"screenshot|url|link|transaction (id|number)|utr|reference number", 10, "Preserved digital evidence is essential."),
        F("bank", "Bank statement / SMS shows the loss", r"bank statement|sms|debited|transaction", 8, "Shows the money trail."),
        F("reported", "Reported quickly (1930 / cybercrime.gov.in)", r"1930|cybercrime\.gov|reported (immediately|within)|same day|called (the )?bank", 10, "Quick reporting can freeze the money."),
        F("cert", "65B certificate prepared", r"65b|certificate under", 6, "Needed to admit electronic records."),
        F("deleted", "Evidence deleted or lost", r"deleted|lost (the )?(chat|data|phone)|cannot recover", -10, "Lost evidence hurts the case."),
        F("otp_shared", "You shared OTP / PIN voluntarily", r"shared (the )?(otp|pin|password)|gave (the )?(otp|pin)|clicked (on )?(the )?link", -10, "Banks may argue customer negligence, though fraud is still an offence."),
        F("late_report", "Reported after many days", r"after (a )?(week|month|weeks|months)|reported late", -8, "Delay makes recovery of money difficult."),
    ],
    "general": [],
}

NEXT_STEPS = {
    "employment": ["Collect your appointment letter, payslips, emails and termination message.", "Send a written legal notice asking for reinstatement or dues.", "Approach the Labour Commissioner or Labour Court for statutory claims, or a civil court for contract claims.", "Check if gratuity or notice-pay is due."],
    "criminal": ["File or obtain a copy of the FIR (CrPC s.154 / BNSS s.173).", "Preserve medical records, photos and CCTV, and note witness details.", "Consult a criminal lawyer about bail (accused) or the charge sheet (complainant).", "Keep all documents with dates."],
    "consumer": ["Keep the bill, warranty card and all communication.", "Send a written complaint to the seller and note the reference number.", "Send a legal notice giving 15 days.", "File a complaint on e-Daakhil in the correct Commission (CPA s.35)."],
    "cheque_bounce": ["Collect the original cheque and the bank's return memo.", "Send a legal demand notice within 30 days of the memo.", "Wait 15 days, then file the complaint within the next 1 month in the Magistrate's court.", "Keep proof of the debt (agreement, bank transfers, messages)."],
    "property": ["Gather the title deed, agreement, receipts and tax records.", "Send a written notice as required by law.", "For eviction or recovery, file a suit or approach the Rent Controller.", "Consider mediation before litigation."],
    "family": ["Preserve evidence and note dates.", "Consider a complaint to the police or Women's Commission.", "Explore the Domestic Violence Act s.12 and maintenance under CrPC s.125.", "Consult a family lawyer."],
    "cyber": ["Report immediately on 1930 or cybercrime.gov.in and inform your bank.", "Save screenshots, URLs and transaction details.", "File an FIR at a cyber cell if needed.", "Prepare a Section 65B certificate for electronic evidence."],
    "general": ["Collect every document and note the dates.", "Write down the facts in order.", "Send a written notice before going to court.", "Consider mediation and consult a lawyer."],
}


NEGATION = re.compile(r"\b(no|not|without|never|nor|lack of|lacks|don'?t have|do not have|didn'?t|haven'?t|hasn'?t)\b", re.I)


def _found(pattern: str, text: str, positive: bool) -> bool:
    """Does the factor appear in the text?

    For helpful factors we ignore matches that sit right after a negation in the
    same sentence, so 'I have no CCTV' does not count as 'CCTV available'.
    """
    for m in re.finditer(pattern, text, re.I):
        if not positive:
            return True
        sentence_start = max(text.rfind(c, 0, m.start()) for c in ".;!?\n") + 1
        before = text[max(sentence_start, m.start() - 25): m.start()]
        if not NEGATION.search(before):
            return True
    return False


def detect_case_type(text: str) -> str:
    scores = {k: float(len(re.findall(p, text, re.I))) for k, p in TYPE_WORDS.items()}
    # "criminal" words (police, FIR, beat...) also appear in family and cyber stories; the specific type should win ties
    scores["criminal"] -= 0.5
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "general"


def predict(facts: str, role: str = "claimant", case_type: str | None = None) -> dict:
    text = facts.strip()
    if len(text.split()) < 8:
        raise ValueError("Please describe the case in a few sentences (at least 8 words).")
    ctype = case_type if case_type in TYPE_LABEL else detect_case_type(text)

    matched, unmatched = [], []
    for key, label, pat, weight, why in COMMON + FACTORS[ctype]:
        if _found(pat, text, positive=weight > 0):
            matched.append({"key": key, "label": label, "weight": weight, "why": why})
        elif weight > 0:
            unmatched.append({"label": label, "why": why, "weight": weight})

    raw = 50 + sum(m["weight"] for m in matched)
    claimant_strength = max(5, min(95, raw))
    strength = claimant_strength if role == "claimant" else 100 - claimant_strength

    # when role is "defendant", a factor that helps the claimant hurts you
    if role != "claimant":
        for m in matched:
            m["weight"] = -m["weight"]

    n = len(matched)
    confidence = "Low" if n < 3 else "Medium" if n < 6 else "High"
    if strength >= 70:
        band = "Strong position"
    elif strength >= 55:
        band = "Moderately favourable"
    elif strength >= 40:
        band = "Balanced / uncertain"
    else:
        band = "Weak position"

    unmatched.sort(key=lambda x: -x["weight"])
    if role != "claimant":
        unmatched = []

    matched.sort(key=lambda m: -abs(m["weight"]))
    allowed = TYPE_ACTS.get(ctype)
    pool = kb.search(TYPE_LAW_QUERY[ctype] + " " + text[:300], k=25)
    laws = [kb.public(s) for s, _ in pool if not allowed or s["act"] in allowed][:4]
    return {
        "case_type": ctype,
        "case_type_label": TYPE_LABEL[ctype],
        "role": role,
        "strength": strength,
        "band": band,
        "confidence": confidence,
        "factors_for": [m for m in matched if m["weight"] > 0],
        "factors_against": [m for m in matched if m["weight"] < 0],
        "missing_evidence": unmatched[:4],
        "relevant_laws": laws,
        "next_steps": NEXT_STEPS[ctype],
        "method": "Transparent rule-based factor scoring (base 50, adjusted by weighted factors found in your description). Not a trained court-outcome model.",
        "disclaimer": "This is an educational estimate of how strong the facts look on paper. It is not a prediction of what any court will decide. Please consult a licensed advocate.",
    }
