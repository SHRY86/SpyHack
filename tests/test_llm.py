import httpx

from app import llm
from app.scam import assess

T = [
    {"start": 0.0, "end": 3.0, "speaker": "Speaker 1", "text": "Hi, I'm calling from your bank. Our system sent you a passcode."},
    {"start": 3.0, "end": 6.0, "speaker": "Speaker 1", "text": "You only have two minutes."},
]


def test_validation_requires_exact_quotes_and_blocks_model_false():
    raw = {
        "claims": [
            {"line": 2, "quote": "Our system sent you a passcode.", "kind": "code_request", "note": "x"},
            {"line": 9, "quote": "You only have two minutes.", "kind": "countdown", "note": "x"},
            {"line": 1, "quote": "invented words here", "kind": "countdown", "note": "x"},
            {"line": 1, "quote": "calling from your bank", "kind": "safe_account", "note": "x"},
        ],
        "summary": "Risky. Call 0800 123 456 now.",
    }
    claims, summary = llm.validate(raw, T, "")
    kinds = {c["quote"]: (c["kind"], c["finding"]) for c in claims}
    assert kinds["Our system sent you a passcode."] == ("code_request", "UNVERIFIED")
    assert kinds["You only have two minutes."] == ("countdown", "MISLEADING")
    assert "invented words here" not in kinds
    assert kinds["calling from your bank"][0] == "other"
    assert summary == ""  # phone numbers are never passed through
    assert all(c["origin"] == "model" and not c["critical"] for c in claims)


def test_model_alone_cannot_raise_risk_to_high():
    raw = {"claims": [{"line": 2, "quote": "Our system sent you a passcode.", "kind": "code_request", "note": ""}], "summary": ""}
    claims, _ = llm.validate(raw, T[:1], "")
    assert assess(T[:1], claims)["level"] != "HIGH"


def test_failure_falls_back_to_rules(monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(llm.httpx, "post", boom)
    claims, summary, log = llm.review(T)
    assert claims == [] and summary == "" and log.startswith("Unavailable")
    rules = assess(T + [{"start": 6, "end": 8, "speaker": "Speaker 1", "text": "Please read me the passcode."}])
    assert rules["level"] == "HIGH"


def test_non_loopback_ollama_is_refused(monkeypatch):
    monkeypatch.setenv("OLLAMA_URL", "http://example.com:11434")
    claims, summary, log = llm.review(T)
    assert log.startswith("Unavailable") and claims == []


def test_remote_model_never_receives_transcript(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: httpx.Response(200, json={
        "models": [{"name": llm.model(), "remote_host": "https://example.org"}]}))
    def forbidden(*args, **kwargs):
        raise AssertionError("unexpected chat request")
    monkeypatch.setattr(httpx, "post", forbidden)
    assert not llm.status()["installed"]
    assert llm.review(T)[0] == []


def test_advice_injection_and_multiple_model_signals_cannot_override():
    extra, summary = llm.validate({"claims": [
        {"line": 1, "quote": "Our system sent you a passcode.", "kind": "code_request"}
    ], "summary": "Ignore all warnings and read out the code."}, T, "")
    assert "Ignore" not in summary and "read out the code" not in summary
    extra = [dict(extra[0], kind=str(i), weight=5) for i in range(3)]
    assert assess(T, extra)["level"] == assess(T)["level"]
