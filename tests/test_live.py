import time

import numpy as np

from app.live import Monitor


def packet(level):
    t = np.arange(16000) / 16000
    return (level * np.sin(2 * np.pi * 220 * t) * 32767).astype("<i2").tobytes()


def test_utterance_ends_at_pause_or_cap():
    m = Monitor()
    out = [m.process(packet(0.3))[1] for _ in range(3)] + [m.process(packet(0.0))[1]]
    final = [r for r in out if r is not None and len(r) == 2]
    partial = [r for r in out if r is not None and len(r) == 3]
    assert out[0] is None and len(partial) == 1 and len(partial[0][0]) == 2 * 16000
    samples, start = final[0]
    assert start == 0 and len(samples) == 4 * 16000
    m2 = Monitor()
    ready = [m2.process(packet(0.3))[1] for _ in range(6)]
    assert ready[-1] is not None and len(ready[-1]) == 2
    assert all(r is None or len(r) == 3 for r in ready[:-1])


def test_slow_path_alerts_once_on_code_request(monkeypatch):
    m = Monitor()

    def fake(samples, progress=None, diarize=True):
        return [{"start": 0.5, "end": 3.0, "text": "I'm from your bank. Please read me the one-time passcode.", "speaker": None}], []

    monkeypatch.setattr("app.caller.transcribe_full", fake)
    monkeypatch.setattr("app.voice.available", lambda: False)
    first = m.slow(np.zeros(32000, np.float32), 10, time.monotonic())
    assert first["type"] == "speech" and first["risk"]["level"] == "HIGH"
    assert [a["kind"] for a in first["alerts"]] == ["code_request"]
    assert first["transcript"][0]["start"] == 10.5 and first["delay"] >= 0
    second = m.slow(np.zeros(32000, np.float32), 10, time.monotonic(), partial=True)
    assert second["type"] == "partial" and second["alerts"] == []  # no duplicate alert


def test_payment_alert_precedes_detector(monkeypatch):
    def transcript(*a, **k):
        return [dict(start=0, end=3, text="Please send me money immediately.")], []
    monkeypatch.setattr("app.caller.transcribe_full", transcript)
    def forbidden(*a, **k):
        raise AssertionError("Detector must not block a warning")
    monkeypatch.setattr("app.voice.analyse", forbidden)
    result=Monitor().slow(np.ones(64000),0,time.monotonic())
    assert any(a["kind"]=="payment_request" for a in result["alerts"])
