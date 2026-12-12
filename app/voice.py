"""Synthetic-voice evidence with Pellav2 (ONNX export of the MIT-licensed upstream revision).

Preprocessing follows the upstream pellav2_infer.py for each 4 s window: mean removal,
20 Hz zero-phase high-pass, BS.1770 loudness to -23 LUFS, Kaldi fbank (80 mel, Povey
window, x32768), per-window mean/variance normalisation, frame pairs stacked to 160-d.
The output is logit(fake). p_fake >= 0.5 is the upstream decision rule. It was not tuned here.
"""

from functools import cache
from pathlib import Path

import numpy as np

MODEL = Path("models/pellav2/model_fp32.onnx")
RATE = 16000
WINDOW = 4 * RATE
HOP = 2 * RATE
TARGET_LUFS = -23.0
QUIET_DB = -45.0
MIN_WINDOWS = 3


def available():
    return MODEL.exists() and Path(str(MODEL) + ".data").exists()


@cache
def session():
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 6
    return ort.InferenceSession(str(MODEL), options, providers=["CPUExecutionProvider"])


@cache
def meter():
    import pyloudnorm

    return pyloudnorm.Meter(RATE)


@cache
def highpass():
    from scipy.signal import butter

    return butter(2, 20.0, btype="highpass", fs=RATE, output="sos")


def loudness(x):
    try:
        v = meter().integrated_loudness(x.astype(np.float64))
        if np.isfinite(v):
            return float(v)
    except ValueError:
        pass
    return float(20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-9) - 0.691)


def prepare(x):
    from scipy.signal import sosfiltfilt

    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean()
    x = sosfiltfilt(highpass(), x)
    gain = float(np.clip(TARGET_LUFS - loudness(x), -40.0, 40.0))
    x = np.clip(x * 10 ** (gain / 20), -1.0, 1.0).astype(np.float32)
    if len(x) < WINDOW:
        x = np.concatenate([x, np.zeros(WINDOW - len(x), np.float32)])
    return x[:WINDOW]


def features(x):
    import kaldi_native_fbank as knf

    opts = knf.FbankOptions()
    opts.frame_opts.dither = 0.0
    opts.frame_opts.samp_freq = RATE
    opts.frame_opts.window_type = "povey"
    opts.mel_opts.num_bins = 80
    fbank = knf.OnlineFbank(opts)
    fbank.accept_waveform(RATE, (x * 32768.0).tolist())
    fbank.input_finished()
    f = np.array([fbank.get_frame(i) for i in range(fbank.num_frames_ready)], dtype=np.float32)
    f = (f - f.mean(0, keepdims=True)) / np.sqrt(f.var(0, keepdims=True, ddof=1) + 1e-7)
    n = f.shape[0] // 2 * 2
    return f[:n].reshape(n // 2, 160)


def score_windows(windows):
    if not windows:
        return []
    feats = np.stack([features(prepare(w)) for w in windows]).astype(np.float32)
    logits = []
    for i in range(0, len(feats), 8):
        logits.extend(session().run(["logits"], {"input_features": feats[i : i + 8]})[0].tolist())
    return [float(1 / (1 + np.exp(-v))) for v in logits]


def dbfs(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


def owner(start, end, turns):
    if not turns:
        return "All speech"
    share = {}
    for a, b, who in turns:
        share[who] = share.get(who, 0) + max(0.0, min(b, end) - max(a, start))
    who, overlap = max(share.items(), key=lambda kv: kv[1]) if share else (None, 0)
    return who if overlap >= 0.7 * (end - start) else None


def speech_share(start, end, transcript):
    covered = sum(max(0.0, min(s["end"], end) - max(s["start"], start)) for s in transcript)
    return covered / (end - start)


def verdict(scores):
    if len(scores) < MIN_WINDOWS:
        return "uncertain", f"Only {len(scores)} usable window(s)."
    median = float(np.median(scores))
    high = float(np.mean(np.array(scores) >= 0.5))
    if median >= 0.5 and high >= 0.6:
        return "likely synthetic", f"{high:.0%} of windows scored as synthetic."
    if median < 0.5 and high <= 0.2:
        return "likely human", f"{1 - high:.0%} of windows scored as human."
    return "uncertain", f"Windows disagree: {high:.0%} scored as synthetic."


def analyse(samples, turns=(), transcript=None, progress=None):
    """Slide 4 s windows (2 s hop) over speech, skip silence, score per speaker."""
    if not available():
        return {"overall": "uncertain", "reason": "Synthetic-voice model not installed.", "speakers": [], "timeline": []}
    samples = np.asarray(samples, dtype=np.float32)
    candidates = []
    for start in range(0, max(1, len(samples) - WINDOW + 1), HOP):
        chunk = samples[start : start + WINDOW]
        a, b = start / RATE, (start + len(chunk)) / RATE
        if len(chunk) < RATE * 2 or dbfs(chunk) < QUIET_DB:
            continue
        if transcript is not None and speech_share(a, b, transcript) < 0.5:
            continue
        candidates.append((a, b, owner(a, b, turns), chunk))
    timeline = []
    for i in range(0, len(candidates), 8):
        batch = candidates[i : i + 8]
        for (a, b, who, _), p in zip(batch, score_windows([c[3] for c in batch])):
            timeline.append(dict(start=round(a, 2), end=round(b, 2), speaker=who, p_fake=round(p, 3)))
        if progress:
            progress(min(1.0, (i + 8) / max(1, len(candidates))))
    speakers = []
    names = sorted({who for _, _, who in turns} | {w["speaker"] for w in timeline if w["speaker"]})
    for who in names:
        scores = [w["p_fake"] for w in timeline if w["speaker"] == who]
        label, why = verdict(scores)
        speakers.append(
            dict(speaker=who, label=label, reason=why, windows=len(scores), median=round(float(np.median(scores)), 3) if scores else None)
        )
    labels = {s["label"] for s in speakers}
    if not speakers:
        overall, reason = "uncertain", "Not enough clear single-speaker speech to score."
    elif "likely synthetic" in labels:
        overall = "likely synthetic"
        reason = "At least one speaker's voice scored as synthetic in most windows."
    elif labels == {"likely human"}:
        overall, reason = "likely human", "Every speaker scored as human in most windows."
    else:
        overall, reason = "uncertain", "The detector did not give a consistent answer."
    return dict(
        overall=overall,
        reason=reason + " Pellav2, 4-second windows, upstream threshold 0.5.",
        speakers=speakers,
        timeline=timeline,
    )
