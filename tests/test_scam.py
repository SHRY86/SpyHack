import json
from pathlib import Path

from app.scam import assess, place_time


def segs(*lines, speaker=None):
    out, t = [], 0.0
    for line in lines:
        who, text = line if isinstance(line, tuple) else (speaker, line)
        out.append({"start": t, "end": t + 2.5, "text": text, "speaker": who})
        t += 3
    return out


# Invented scam with a different bank, names and wording from the demo.
SCAM = segs(
    "Hello, is that Mr Patel?",
    "Hi Raj, I'm Tom ringing from the security department at Barclays.",
    "This call is on a recorded line.",
    "We've seen a fraudulent transaction and your account may be compromised.",
    "You have only five minutes before the money leaves your account.",
    "I've sent a verification code to your phone, can you read it out to me?",
    "Don't worry about that warning, it's just a disclaimer for customers.",
    "As a senior fraud officer I need that code now.",
)

GENUINE = segs(
    "Hello, this is Priya from the fraud team at Northfield Bank.",
    "Please don't share any passcode or PIN with me, we will never ask you for your PIN or passcode.",
    "We noticed an unusual payment of forty pounds on your card this morning.",
    "You don't need to confirm anything on this call.",
    "Please hang up and call the number on the back of your card, or check your banking app.",
    "Take your time, there's no rush.",
)

CHAT = segs(
    ("A", "Hi Sam, are we still on for dinner on Friday?"),
    ("B", "Yes, thanks Jo, I booked the table for seven."),
    ("A", "Great. Can you send me the code for the gate when you get a chance?"),
    ("B", "Sure, I'll text it. See you then."),
)


def findings(result):
    return {c["kind"]: c["finding"] for c in result["claims"]}


def test_invented_scam_is_high_with_false_claims():
    r = assess(SCAM)
    f = findings(r)
    assert r["level"] == "HIGH"
    assert f["code_readout"] == "FALSE" or f["code_request"] == "FALSE"
    assert f["warning_dismissal"] == "FALSE"
    assert f["countdown"] == "MISLEADING"
    assert f["recorded_line"] == "MISLEADING"
    assert f["bank_identity"] == "UNVERIFIED"
    assert f["card_cloned"] == "UNVERIFIED"
    assert f["authority"] == "MISLEADING"
    assert f["name_mismatch"] == "MISLEADING"
    assert r["bank"] == "Barclays"
    assert r["action"].startswith("Hang up now. Do not read out any code")


def test_directives_are_ordered_and_complete():
    items = [d["text"] for d in assess(SCAM)["directives"]]
    assert items[0].startswith("Do not read out")
    assert items[1].startswith("Hang up")
    joined = " ".join(items)
    for needle in ("159", "0300 123 2040", "reportfraud.police.uk", "101", "7726", "immediately"):
        assert needle in joined
    assert joined.index("159") < joined.index("Report Fraud")


def test_genuine_bank_call_is_not_flagged():
    r = assess(GENUINE)
    assert r["level"] == "LOW"
    assert "FALSE" not in findings(r).values()
    assert "CONSISTENT" in findings(r).values()


def test_ordinary_conversation_is_low():
    r = assess(CHAT)
    assert r["level"] == "LOW"
    assert "FALSE" not in findings(r).values()
    assert "name_mismatch" not in findings(r)


def test_negated_request_is_not_a_request():
    r = assess(segs("We will never ask you to read out a passcode or share your PIN."))
    assert "FALSE" not in findings(r).values()


def test_hsbc_code_request_cites_hsbc():
    r = assess(segs("I'm calling from HSBC.", "Please read me the one-time passcode we texted."))
    row = next(c for c in r["claims"] if c["finding"] == "FALSE")
    assert row["sources"] == ["hsbc"] and "HSBC says" in row["reason"]
    assert any("03457 404 404" in d["text"] for d in r["directives"])


def test_every_cited_source_is_dated_and_quoted():
    data = json.loads(Path("data/guidance.json").read_text())["sources"]
    r = assess(SCAM)
    for row in r["claims"]:
        for key in row["sources"]:
            assert data[key]["url"].startswith("https://") and data[key]["checked"]
    for d in r["directives"]:
        for key in d["sources"]:
            assert data[key]["quotes"]


def test_mentioned_place_does_not_locate_recording():
    result = {"transcript": segs("Did you spend money at a shop in London?"), "areas": [], "grid": {}, "meta": {}}
    out = place_time(result)
    assert out["status"] == "Not determined"
    assert any("London" in n and "does not show" in n for n in out["notes"])


def test_no_speech_cannot_be_assessed():
    r = assess([])
    assert r["level"] == "LOW" and "cannot be assessed" in r["action"]


def test_pipeline_never_reads_ground_truth():
    for path in list(Path("app").rglob("*.py")) + list(Path("app/static").glob("*.js")):
        assert "docs/demo" not in path.read_text() and "demo/script" not in path.read_text()


def test_action_sources_and_phone_format():
    result = assess(SCAM)
    steps = result["directives"]
    assert "“Call” followed by" in steps[-1]["text"]
    assert "reportcall" in steps[-1]["sources"]
    assert "reportfraud" in steps[-2]["sources"]
    assert all(key in result["sources"] for step in steps for key in step["sources"])
    assert "159" not in assess(segs("Let's go for a walk."))["directives"][0]["text"]
