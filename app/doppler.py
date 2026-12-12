"""Experimental aircraft Doppler analysis.

Tracks the strongest tonal ridge through an aircraft sound and fits a straight, level,
constant-speed pass. The closed-form pass model (straight_line_curve) is adapted from
Provenance by Jeff Dumps (https://github.com/jdak907/provenance, provenance_fx/physics.py),
MIT License, Copyright (c) 2026 Jeff Dumps. Untested against ADS-B ground truth here.
"""

import numpy as np

C = 343.0
RATE = 16000


def doppler(f0, vr, c=C):
    return f0 * c / (c + vr)


def straight_line_curve(t_rx, f0, v, d, t_cpa_rx, c=C):
    """Heard frequency for a straight pass, with emission-time correction (Provenance, MIT)."""
    t_rx = np.asarray(t_rx, dtype=float)
    v = min(abs(v), 0.95 * c)
    d = max(abs(d), 1.0)
    te0 = t_cpa_rx - d / c
    T = t_rx - te0
    a = c * c - v * v
    disc = v * v * c * c * T * T + a * d * d
    u = (c * c * T - np.sqrt(disc)) / a
    vr = v * v * u / np.sqrt(v * v * u * u + d * d)
    return doppler(f0, vr, c)


def ridge(samples, lo=40.0, hi=2000.0):
    """Per-frame dominant tone after removing stationary lines, with continuity."""
    from scipy.signal import stft

    f, t, z = stft(samples, fs=RATE, nperseg=8192, noverlap=8192 - 2000)
    band = (f >= lo) & (f <= hi)
    p = 10 * np.log10(np.abs(z[band]) ** 2 + 1e-12)
    p = p - np.median(p, axis=1, keepdims=True)  # suppress steady hum and tones
    freqs = f[band]
    track, strength, prev = [], [], None
    for j in range(p.shape[1]):
        col = p[:, j]
        if prev is not None:
            near = np.abs(freqs - prev) <= 0.04 * prev + 3
            col = np.where(near, col, col - 6)
        k = int(np.argmax(col))
        track.append(freqs[k])
        strength.append(p[k, j] - np.median(p[:, j]))
        prev = freqs[k]
    return t, np.array(track), np.array(strength)


def fit(samples, offset=0.0):
    """Return a pass estimate or a reason for abstaining."""
    from scipy.optimize import least_squares

    samples = np.asarray(samples, dtype=np.float32)
    if len(samples) < 8 * RATE:
        return {"usable": False, "reason": "Needs at least 8 s of aircraft sound."}
    t, f, s = ridge(samples)
    keep = s >= 6
    if keep.sum() < 12:
        return {"usable": False, "reason": "No sustained tonal ridge to follow."}
    tt, ff, ww = t[keep], f[keep], np.sqrt(s[keep])
    hi, lo = np.percentile(ff, 92), np.percentile(ff, 8)
    if hi / max(lo, 1) < 1.02:
        return {"usable": False, "reason": "The tone does not fall as a passing aircraft would."}
    f0 = 2 * hi * lo / (hi + lo)
    v = float(np.clip(C * (hi - lo) / (hi + lo), 10, 290))
    tc = float(tt[np.argmin(np.abs(ff - f0))])

    def resid(p):
        return ww * (straight_line_curve(tt, p[0], p[1], p[2], p[3]) - ff)

    best = None
    for d0 in (150, 300, 600, 1000, 1600, 2500, 4000, 6000):
        r = least_squares(
            resid,
            [f0, v, d0, tc],
            bounds=([10, 5, 30, tt[0] - 60], [2000, 300, 15000, tt[-1] + 60]),
            loss="soft_l1",
            f_scale=1.0,
        )
        if best is None or r.cost < best.cost:
            best = r
    f0, v, d, tcpa = best.x
    rms = float(np.sqrt(np.mean((straight_line_curve(tt, *best.x) - ff) ** 2)))
    inside = tt[0] + 2 < tcpa < tt[-1] - 2
    plausible = 30 <= v <= 290 and rms <= 0.02 * f0 and inside
    return {
        "usable": bool(plausible),
        "reason": (
            "Ridge fits a straight pass. Experimental and untested against flight records."
            if plausible
            else "Fit is not convincing (speed, residual or closest approach outside the clip)."
        ),
        "base_hz": round(float(f0), 1),
        "speed_ms": round(float(v), 1),
        "closest_m": round(float(d)),
        "closest_at": round(float(tcpa) + offset, 1),
        "residual_hz": round(rms, 2),
        "points": int(keep.sum()),
        "ridge": [[round(float(a) + offset, 2), round(float(b), 1)] for a, b in zip(tt, ff)],
    }


AIRCRAFT = {"aircraft", "fixed-wing aircraft, airplane", "jet engine", "propeller, airscrew", "helicopter", "aircraft engine", "airplane"}


def passes(samples, events):
    """Fit each aircraft-labelled stretch of at least 8 s (main or background label)."""
    spans = []
    for e in events:
        names = {e["label"].lower(), (e.get("guess") or "").lower()}
        if e.get("background"):
            names.add(e["background"]["label"].lower())
        if names & AIRCRAFT:
            if spans and e["start"] <= spans[-1][1] + 1:
                spans[-1][1] = max(spans[-1][1], e["end"])
            else:
                spans.append([e["start"], e["end"]])
    out = []
    for a, b in spans[:5]:
        if b - a >= 8:
            r = fit(np.asarray(samples[int(a * RATE) : int(b * RATE)]), a)
            out.append({"start": a, "end": b, **r})
    return out
