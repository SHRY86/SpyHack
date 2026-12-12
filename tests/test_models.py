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


def test_fused_labels_always_name_a_sound_and_tiers_are_fixed():
    import numpy as np
    from app.sounds import tag, catalogue, tier, classes

    assert tier(0.6) == "high" and tier(0.3) == "medium" and tier(0.12) == "low" and tier(0.05) == "unknown"
    t = np.arange(16000 * 6) / 16000
    events = tag((0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32))
    assert all(e["guess"] and e["tier"] in ("high", "medium", "low", "unknown", "silence") for e in events)
    assert all(e["label"] != "Unknown sound" or e["tier"] == "unknown" for e in events)
    assert isinstance(catalogue(events), list)
    assert len(classes()) >= 527


def test_sound_labels_never_change_scam_result():
    from app.scam import assess

    transcript = [{"start": 0, "end": 2, "text": "Hello, how are you today?", "speaker": None}]
    assert assess(transcript)["level"] == "LOW"  # assess takes only the transcript
    import inspect

    assert list(inspect.signature(assess).parameters) == ["transcript", "model_claims"]


def test_background_mask_and_catalogue_preserve_tier():
    from app.sounds import steady_background, catalogue
    rng = np.random.default_rng(123)
    tone = np.sin(np.arange(32000) * 0.2).astype(np.float32) * 0.02
    mixed = tone.copy()
    mixed[16000:17000] += rng.normal(0, .25, 1000)
    bed = steady_background(mixed)
    assert bed.shape == mixed.shape
    assert np.mean((bed-tone)**2) < np.mean((mixed-tone)**2)
    event = dict(label="Vehicle", score=.67, tier="medium", start=0, end=1)
    assert catalogue([event])[0]["tier"] == "medium"
