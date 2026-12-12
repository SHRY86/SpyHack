"""Track drifting mains tones, with one estimate per second."""

import numpy as np
from scipy.signal import firwin, resample_poly


def extract(x):
    seconds = len(x) // 16000
    if seconds < 4:
        return dict(
            trace=[],
            quality="Too short",
            usable=False,
            reason="At least 90 seconds needed to compare grid times.",
        )
    # Filter before decimation so 300/350/400/450 Hz cannot fold into hum bands.
    mid = resample_poly(x[: seconds * 16000], 1, 8, window=("kaiser", 14))
    low = resample_poly(
        mid, 1, 4, window=firwin(401, 250, fs=2000, window=("kaiser", 14))
    )
    frames = np.lib.stride_tricks.sliding_window_view(low, 2000)[::500]
    magnitudes = np.abs(np.fft.rfft(frames * np.hanning(2000), n=8000, axis=1))
    estimates = []
    for h in (1, 2, 3, 4):
        centre = h * 50 * 16
        width = 8 * h
        band = magnitudes[:, centre - width : centre + width + 1]
        peak = band.argmax(axis=1) + centre - width
        idx = np.arange(len(peak))
        a, b, c = np.log(
            magnitudes[idx[:, None], peak[:, None] + np.arange(-1, 2)] + 1e-12
        ).T
        frac = np.clip((a - c) / np.minimum(2 * (a - 2 * b + c), -1e-10), -0.5, 0.5)
        freq = (peak + frac) / (16 * h)
        sides = np.arange(64, 193)
        noise = np.median(magnitudes[:, centre + np.r_[-sides, sides]], axis=1)
        strength = 20 * np.log10((band.max(axis=1) + 1e-10) / (noise + 1e-10))
        good = (strength >= 16) & (abs(freq - 50) < 0.45) & (band.max(axis=1) > 0.002)
        estimates.append(
            (float(good.mean()), float(np.median(strength)), h, freq, good)
        )
    coverage, snr, h, freq, good = max(estimates, key=lambda est: est[:2])
    conflict = False
    for cov, level, other, values, valid in estimates:
        if other != h and cov > 0.7 and level > 20 and coverage >= 0.85:
            common = valid & good
            if np.median(np.abs(values[common] - freq[common])) > 0.012:
                conflict = True
    trace = [round(float(v), 4) if ok else None for v, ok in zip(freq, good)]
    reason = ""
    if coverage < 0.85:
        reason = "Weak or intermittent hum."
    elif seconds < 90:
        reason = "Short signal. At least 90 seconds needed."
    elif conflict:
        reason = "Hum bands disagree. Multiple sources may be present."
    elif np.std(freq[good]) < (0.006 if snr >= 40 else 0.012):
        reason = "Too little frequency variation."
    return dict(
        trace=trace,
        harmonic=h,
        coverage=round(coverage, 3),
        snr=round(snr, 1),
        quality="Usable" if not reason else "Limited",
        usable=not reason,
        reason=reason,
    )
