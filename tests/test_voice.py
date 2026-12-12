import numpy as np
import pytest

from app import voice


def test_verdict_rules_need_agreement():
    assert voice.verdict([0.9, 0.95])[0] == "uncertain"
    assert voice.verdict([0.9, 0.95, 0.99])[0] == "likely synthetic"
    assert voice.verdict([0.01, 0.02, 0.6, 0.01, 0.03])[0] == "likely human"
    assert voice.verdict([0.9, 0.1, 0.8, 0.2])[0] == "uncertain"


def test_owner_requires_most_of_window():
    turns = [(0, 3, "Speaker 1"), (3, 8, "Speaker 2")]
    assert voice.owner(4, 8, turns) == "Speaker 2"
    assert voice.owner(1, 5, turns) is None
    assert voice.owner(0, 4, []) == "All speech"


@pytest.mark.skipif(not voice.available(), reason="Pellav2 model not installed")
def test_silence_is_skipped_and_features_have_model_shape():
    out = voice.analyse(np.zeros(16000 * 10, np.float32))
    assert out["timeline"] == [] and out["overall"] == "uncertain"
    rng = np.random.default_rng(0)
    f = voice.features(voice.prepare(rng.normal(0, 0.1, 64000).astype(np.float32)))
    assert f.shape == (199, 160) and abs(float(f.mean())) < 0.05
