"""Experimental mains flicker from video (frame-mean alias method).

Lights on AC mains flicker at twice the mains frequency. With a global-shutter style
frame mean, 100 Hz flicker aliases to a = 100 - round(100/fps)*fps. When |a| is too
small (for example 25 fps in a 50 Hz country) the method refuses. The approach follows
Provenance (github.com/jdak907/provenance, provenance_fx/enf/video.py, MIT, Jeff Dumps);
this compact implementation is ours, ignores rolling-shutter rows and is untested on
real camera footage.
"""

import numpy as np


def luma_means(raw, limit=60 * 30):
    """Mean brightness per frame and the frame rate, using PyAV."""
    import av

    raw.seek(0)
    with av.open(raw, options={"protocol_whitelist": "none"}) as container:
        if not container.streams.video:
            return None, None
        stream = container.streams.video[0]
        fps = float(stream.average_rate or 0)
        means = []
        for frame in container.decode(stream):
            y = frame.to_ndarray(format="gray")
            means.append(float(y.mean()))
            if len(means) >= limit:
                break
    raw.seek(0)
    return np.array(means), fps


def alias(nominal, fps):
    flicker = 2 * nominal
    return flicker - round(flicker / fps) * fps


def track(means, fps, nominal=50, window=8.0):
    """Return a mains-frequency trace from flicker, or a refusal."""
    if means is None or fps <= 0:
        return {"usable": False, "reason": "No video track."}
    a = alias(nominal, fps)
    if abs(a) < 0.08 or abs(a) > fps / 2 - 0.5:
        return {"usable": False, "reason": f"At {fps:.2f} fps, {2 * nominal} Hz flicker aliases to {a:.2f} Hz and cannot be tracked by frame means."}
    if len(means) < fps * window * 2:
        return {"usable": False, "reason": "Needs at least 16 s of steady video."}
    x = means - np.convolve(means, np.ones(int(fps)) / int(fps), "same")
    n = int(fps * window)
    pad = 8 * n
    freqs = np.fft.rfftfreq(pad, 1 / fps)
    band = (freqs > abs(a) - 0.3) & (freqs < abs(a) + 0.3)
    if band.sum() < 3:
        return {"usable": False, "reason": "Frequency band too narrow at this frame rate."}
    trace, snr = [], []
    for start in range(0, len(x) - n, int(fps)):
        seg = x[start : start + n] * np.hanning(n)
        spec = np.abs(np.fft.rfft(seg, pad)) ** 2
        k = int(np.argmax(np.where(band, spec, 0)))
        if 0 < k < len(spec) - 1:
            al, be, ga = np.log(spec[k - 1 : k + 2] + 1e-20)
            k = k + 0.5 * (al - ga) / (al - 2 * be + ga)
        observed = k * fps / pad
        snr.append(10 * np.log10(spec[int(round(k))] / (np.median(spec[band]) + 1e-20)))
        # Observed alias moves with mains: d(alias) = 2 * d(mains) * sign(a).
        trace.append(nominal + np.sign(a) * (observed - abs(a)) / 2)
    good = float(np.mean(np.array(snr) > 6)) if snr else 0
    if good < 0.6:
        return {"usable": False, "reason": "No clear flicker line in the video.", "alias_hz": round(a, 3)}
    return {
        "usable": True,
        "reason": "Flicker line tracked. Experimental: compare with grid data before drawing conclusions.",
        "alias_hz": round(a, 3),
        "trace": [round(float(v), 4) for v in trace],
        "coverage": round(good, 2),
    }
