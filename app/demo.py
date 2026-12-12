import wave
import io
import numpy as np
from .grid import reference
from .media import RATE


def generate():
    _, hz = reference()
    drift = np.repeat(hz[300:420], RATE)
    phase = np.cumsum(drift) * 2 * np.pi / RATE
    rng = np.random.default_rng(2026)
    audio = (
        0.09 * np.sin(phase)
        + 0.05 * np.sin(2 * phase)
        + 0.007 * rng.normal(size=len(drift))
    )
    t = np.arange(len(audio)) / RATE
    for start in [0, 34, 72, 101]:
        for i, f in enumerate([392, 494, 587, 740, 784, 740, 587, 494]):
            s = t - start - i * 0.55
            pick = (s >= 0) & (s < 2)
            a = s[pick]
            audio[pick] += 0.24 * np.sin(2 * np.pi * f * a) * np.exp(-2 * a)
    out = io.BytesIO()
    with wave.open(out, "wb") as fp:
        fp.setparams((1, 2, RATE, 0, "NONE", ""))
        fp.writeframes((audio * 32767).astype("<i2").tobytes())
    return out.getvalue()
