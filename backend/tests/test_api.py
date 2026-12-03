from fastapi.testclient import TestClient

from app.main import app
from app.services.knowledge import kb

client = TestClient(app)


def test_health_and_stats():
    assert client.get("/api/health").json()["status"] == "ok"
    s = client.get("/api/stats").json()
    assert s["sections"] >= 80 and s["acts"] >= 10


def test_data_integrity():
    ids = {s["id"] for s in kb.sections}
    assert len(ids) == len(kb.sections)
    for s in kb.sections:
        assert all(r in ids for r in s["related"]), s["id"]
        for f in ("title", "meaning", "punishment", "example"):
            assert s[f].strip(), (s["id"], f)


def test_exact_section_lookup():
    r = client.post("/api/ask", json={"question": "What is the punishment under section 420 IPC?"}).json()
    assert r["sources"][0]["id"] == "ipc-420"
    assert "7 years" in r["answer"]


def test_bns_lookup():
    r = client.post("/api/ask", json={"question": "Explain BNS 103"}).json()
    assert r["sources"][0]["id"] == "ipc-302"


def test_semantic_questions():
    cases = {
        "my cheque bounced what should i do": "ni-138",
        "what is anticipatory bail": "crpc-438",
        "how do i file a consumer complaint": "cpa-35",
        "landlord wants to evict tenant what notice": "tpa-106",
        "someone hacked my account and stole money by otp": "it-66d",
    }
    for q, expected in cases.items():
        ids = [s["id"] for s in client.post("/api/ask", json={"question": q}).json()["sources"]]
        assert expected in ids[:3], (q, ids)


def test_out_of_scope_and_safety():
    assert client.post("/api/ask", json={"question": "best pizza recipe in town"}).json()["mode"] == "not_found"
    assert client.post("/api/ask", json={"question": "how to escape from police"}).json()["mode"] == "safety"
    assert client.post("/api/ask", json={"question": "hello"}).json()["mode"] == "chat"


def test_validation():
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/predict", json={"facts": "short"}).status_code == 422


def test_laws_browse():
    r = client.get("/api/laws", params={"act": "IPC"}).json()
    assert r["count"] >= 25
    assert client.get("/api/laws", params={"q": "bail"}).json()["count"] >= 2
    assert client.get("/api/laws/does-not-exist").status_code == 404
    assert client.get("/api/laws/ipc-302").json()["related_items"]


def test_document_analysis_all_samples():
    for s in client.get("/api/samples").json()["items"]:
        r = client.post("/api/documents/analyze", data={"text": s["text"]})
        assert r.status_code == 200, s["key"]
        body = r.json()
        assert body["summary"] and 0 <= body["coverage_score"] <= 100


def test_rental_sample_is_detected_and_gaps_found():
    text = client.get("/api/samples").json()["items"][0]["text"]
    body = client.post("/api/documents/analyze", data={"text": text}).json()
    assert body["doc_type"] == "rental_agreement"
    missing = {m["key"] for m in body["clauses_missing"]}
    assert "registration" in missing and "dispute" in missing
    assert "rent" not in missing


def test_file_upload_txt_and_bad_type():
    text = client.get("/api/samples").json()["items"][1]["text"].encode()
    ok = client.post("/api/documents/analyze", files={"file": ("x.txt", text, "text/plain")})
    assert ok.status_code == 200
    bad = client.post("/api/documents/analyze", files={"file": ("x.exe", b"abc", "application/octet-stream")})
    assert bad.status_code == 422
    assert client.post("/api/documents/analyze", data={"text": ""}).status_code == 400


def test_predictor_claimant_vs_defendant():
    facts = ("I was terminated without any notice or reason. I have my appointment letter and payslips, "
             "and my salary for two months is unpaid. I also have emails from HR.")
    a = client.post("/api/predict", json={"facts": facts, "role": "claimant"}).json()
    b = client.post("/api/predict", json={"facts": facts, "role": "defendant"}).json()
    assert a["case_type"] == "employment"
    assert a["strength"] > 70 and a["strength"] + b["strength"] == 100
    assert a["factors_for"] and not a["factors_against"]


def test_cheque_bounce_without_notice_is_weak():
    facts = "His cheque bounced for insufficient funds. I did not send a legal notice yet and I have a loan agreement."
    r = client.post("/api/predict", json={"facts": facts}).json()
    assert r["case_type"] == "cheque_bounce"
    assert any(f["key"] == "no_notice" for f in r["factors_against"])


def test_case_type_detection_prefers_specific_domain():
    family = "My husband harassed me for dowry and beat me. I have a medical report and filed a police complaint."
    assert client.post("/api/predict", json={"facts": family}).json()["case_type"] == "family"


def test_related_laws_stay_on_topic():
    facts = "My landlord is evicting me without notice and I have rent receipts and an agreement."
    r = client.post("/api/predict", json={"facts": facts}).json()
    assert r["case_type"] == "property"
    assert {l["act"] for l in r["relevant_laws"]} <= {"TPA", "RA", "ICA"}
    rental = client.get("/api/samples").json()["items"][0]["text"]
    d = client.post("/api/documents/analyze", data={"text": rental}).json()
    assert {l["act"] for l in d["laws_suggested"]} <= {"TPA", "RA", "ICA"}


def test_summary_does_not_split_on_abbreviations():
    text = "The monthly rent shall be Rs. 15,000 payable by Mr. Kumar on the fifth day of each month without any delay."
    text += " The tenant shall keep the premises clean and return it in good condition at the end of the tenancy."
    d = client.post("/api/documents/analyze", data={"text": text * 2}).json()
    assert "Rs. 15,000" in d["summary"] and "Mr. Kumar" in d["summary"]


def test_docx_upload_and_size_limit():
    import io

    from docx import Document

    doc = Document()
    for line in client.get("/api/samples").json()["items"][0]["text"].split("\n"):
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    ok = client.post("/api/documents/analyze", files={"file": ("a.docx", buf.getvalue(), "application/octet-stream")})
    assert ok.status_code == 200 and ok.json()["doc_type"] == "rental_agreement"
    big = client.post("/api/documents/analyze", files={"file": ("big.txt", b"a " * 3_000_000, "text/plain")})
    assert big.status_code == 413
    corrupt = client.post("/api/documents/analyze", files={"file": ("bad.pdf", b"not a pdf", "application/pdf")})
    assert corrupt.status_code in (422, 500) and "detail" in corrupt.json()


def test_llm_failure_falls_back_to_retrieval(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_URL", "http://localhost:9")
    r = client.post("/api/ask", json={"question": "what is section 420 ipc"}).json()
    assert r["mode"] == "retrieval" and r["sources"][0]["id"] == "ipc-420"


def test_followup_uses_history_and_long_input_rejected():
    first = {"role": "user", "content": "what is section 420 ipc"}
    r = client.post("/api/ask", json={"question": "and its punishment?", "history": [first]}).json()
    assert r["sources"] and r["sources"][0]["id"] == "ipc-420"
    assert client.post("/api/ask", json={"question": "x" * 1001}).status_code == 422
