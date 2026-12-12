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


def test_conflicting_hum():
    from app.grid import reference

    _, hz = reference()

    def tone(start, h):
        return np.sin(
            np.cumsum(np.repeat(hz[start : start + 120], 16000)) * 2 * np.pi * h / 16000
        )

    result = extract(0.14 * tone(4300, 2) + 0.03 * tone(3600, 1))
    assert not result["usable"] and "disagree" in result["reason"]


def test_grid_import_retains_gaps(tmp_path):
    from scripts.import_grid import convert

    data = tmp_path / "data.csv"
    data.write_text("dtm,f\n2022-01-01 00:00:00,50.12\n2022-01-01 00:00:02,50.13\n")
    convert(data, tmp_path)
    array = np.load(tmp_path / "2022-01.npy")
    assert array[0] == 50.12 and np.isnan(array[1]) and array[2] == 50.13


def test_alias_rejection():
    from app.grid import reference

    _, hz = reference()
    fake = 0.05 * np.sin(
        np.cumsum(np.repeat(500 - hz[2000:2120], 16000)) * 2 * np.pi / 16000
    )
    assert not extract(fake)["usable"]


def test_unobserved_onset():
    from scripts.upgrade_eval import timing

    for seconds, status in timing():
        assert status == ("CAN'T TELL" if seconds else "CONTRADICTED")
