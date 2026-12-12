import numpy as np
from app.sounds import compare, UNKNOWN, tag
from app.caller import transcribe
from app.claims import verdicts, Claims


def pair(name, score):
    return [dict(label=name, mid=name, score=score), dict(score=0.1)]


def test_agreement_rules():
    assert compare(pair("Pant", 0.94), pair("Scratch", 0.81)) == (UNKNOWN, "disputed")
    assert compare(pair("Pant", 0.41), pair("Pant", 0.8)) == (UNKNOWN, "weak")
    assert compare(pair("Pant", 0.93), pair("Pant", 0.2)) == (UNKNOWN, "weak")
    assert compare(pair("Speech", 0.93), pair("Speech", 0.8)) == ("Speech", "agreed")
    assert (
        verdicts(
            Claims(event="Pant"),
            [dict(label="Pant", eligible=False, score=0.98, start=1)],
        )[0]["status"]
        == "CAN'T TELL"
    )


def test_both_models_and_vad():
    x = np.random.default_rng(12).normal(0, 0.01, 32000).astype("float32")
    events = tag(x)
    assert all(len(e["yamnet"]) == len(e["panns"]) == 3 for e in events)
    assert not transcribe(x)


def test_ambient_guard():
    pair_scores = pair("Heart sounds, heartbeat", 0.98)
    assert compare(pair_scores, pair_scores)[0] == UNKNOWN
    events = tag(np.full(16000, 0.0001, np.float32))
    assert all(e["label"] == "Silence" and not e["eligible"] for e in events)
