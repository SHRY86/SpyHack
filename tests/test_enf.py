import numpy as np
from app.enf import extract


def test_harmonic():
    x = np.sin(2 * np.pi * 100.1 * np.arange(16000 * 10) / 16000)
    result = extract(x)
    assert result["harmonic"] == 2 and not result["usable"]
    assert abs(np.mean(result["trace"]) - 50.05) < 0.002


def test_weak():
    for x in [np.zeros(16000 * 5), np.random.default_rng(8).normal(size=16000 * 100)]:
        assert not extract(x)["usable"]


def test_time_search():
    from datetime import timedelta
    from app.grid import reference, search

    base, values = reference()
    phases = np.cumsum(np.repeat(values[300:480], 16000)) * 2 * np.pi / 16000
    hum = extract(0.2 * np.sin(phases))
    for claim in [300, 700]:
        match = search(hum, base + timedelta(seconds=claim), reference())
        assert match["reliable"] and abs(match["offset"] + claim - 300) <= 1
    assert "coverage" in search(hum, base - timedelta(seconds=5), reference())["reason"]
