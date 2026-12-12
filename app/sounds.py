"""Compare the same AudioSet IDs across two independently trained networks."""

import csv
from functools import cache
import numpy as np
import onnxruntime as ort

RATE = 16000
UNKNOWN = "Unknown sound"


@cache
def model(pann=False):
    config = ort.SessionOptions()
    config.intra_op_num_threads = 4
    config.inter_op_num_threads = 1
    name = "Cnn14_16k" if pann else "yamnet"
    session = ort.InferenceSession(
        f"models/{name}.onnx", config, providers=["CPUExecutionProvider"]
    )
    with open("models/panns.csv" if pann else "models/yamnet_class_map.csv") as f:
        rows = list(csv.DictReader(f))
    return session, rows


def top(scores, labels):
    return [
        {
            "label": labels[k]["display_name"],
            "mid": labels[k]["mid"],
            "score": round(float(scores[k]), 4),
        }
        for k in np.argsort(-scores)[:3]
    ]


def compare(yam, pann):
    first = yam[0]
    if first["score"] < 0.7 or first["score"] - yam[1]["score"] < 0.12:
        return UNKNOWN, "weak"
    if first["mid"] != pann[0]["mid"]:
        return UNKNOWN, "disputed"
    if pann[0]["score"] < 0.45 or pann[0]["score"] - pann[1]["score"] < 0.08:
        return UNKNOWN, "weak"
    # Contact/body sources cannot be established from a single ambient channel.
    if first["label"].casefold() in {
        "heart sounds, heartbeat",
        "stomach rumble",
        "pant",
        "panting",
        "silence",
    }:
        return UNKNOWN, "ambiguous source"
    return first["label"], "agreed"


WINDOW = 2 * RATE
HOP = RATE
FRAME = 7680  # YAMNet hop (0.48 s); each frame covers 0.96 s
# Tiers were fixed before measuring and are not tuned on any file.
TIERS = ((0.5, "high"), (0.25, "medium"), (0.1, "low"))


@cache
def ontology():
    import json
    from pathlib import Path

    path = Path("models/ontology.json")
    nodes = json.loads(path.read_text()) if path.exists() else []
    children = {n["id"]: n["child_ids"] for n in nodes}
    names = {n["id"]: n["name"] for n in nodes}

    def below(mid):
        out = set()
        for child in children.get(mid, []):
            out |= {child} | below(child)
        return out

    return children, names, below


@cache
def space():
    """Shared AudioSet ID space for both networks."""
    _, ylabels = model()
    _, plabels = model(True)
    mids = sorted({r["mid"] for r in ylabels} | {r["mid"] for r in plabels})
    index = {m: i for i, m in enumerate(mids)}
    names = {r["mid"]: r["display_name"] for r in plabels}
    names.update({r["mid"]: r["display_name"] for r in ylabels})
    ymap = np.array([index[r["mid"]] for r in ylabels])
    pmap = np.array([index[r["mid"]] for r in plabels])
    both = np.zeros(len(mids), bool)
    both[np.intersect1d(ymap, pmap)] = True
    _, _, below = ontology()
    voice = below("/m/09l8g") | {"/m/09l8g", "/m/028v0c"}  # human voice family and silence
    voice |= below("/t/dd00093") | {"/t/dd00093"}  # acoustic environment (room tone, not a source)
    background = np.array([m not in voice for m in mids])
    return mids, names, ymap, pmap, both, background


def classes():
    mids, names, ymap, pmap, *_ = space()
    ys, ps = set(ymap.tolist()), set(pmap.tolist())
    return [
        {"mid": m, "name": names[m], "yamnet": i in ys, "panns": i in ps}
        for i, m in enumerate(mids)
    ]


def fuse(yam, pann):
    mids, _, ymap, pmap, both, _ = space()
    y = np.zeros(len(mids))
    p = np.zeros(len(mids))
    y[ymap] = yam
    p[pmap] = pann
    # One model alone counts for less than two that agree.
    return np.where(both, (y + p) / 2, 0.8 * np.maximum(y, p)), y, p


def tier(score):
    return next((name for floor, name in TIERS if score >= floor), "unknown")


def specific(scores, k):
    """Prefer a child label when it is nearly as strong as its generic parent."""
    children, _, below = ontology()
    mids = space()[0]
    index = {m: i for i, m in enumerate(mids)}
    while True:
        kids = [index[c] for c in below(mids[k]) if c in index]
        if not kids:
            return k
        best = max(kids, key=lambda i: scores[i])
        if scores[best] < 0.5 * scores[k] or scores[best] < 0.1:
            return k
        k = best


def describe(scores, y, p, mask=None):
    mids, names, *_ = space()
    s = np.where(mask, scores, -1) if mask is not None else scores
    k = specific(s, int(np.argmax(s)))
    order = [i for i in np.argsort(-s)[:6] if i != k][:3]
    agree = k in np.argsort(-y)[:5] and k in np.argsort(-p)[:5]
    t = tier(float(s[k]))
    if t == "high" and not agree:
        t = "medium"
    return dict(
        label=names[mids[k]] if t != "unknown" else UNKNOWN,
        guess=names[mids[k]],
        mid=mids[k],
        tier=t,
        score=round(float(s[k]), 3),
        alternatives=[{"label": names[mids[i]], "score": round(float(s[i]), 3)} for i in order],
    )


def steady_background(window):
    """Estimate sustained energy under changing speech. Artifacts are expected."""
    from scipy import signal
    _, _, z = signal.stft(window, nperseg=512, noverlap=384)
    power = np.abs(z)**2
    floor = np.median(power, axis=1, keepdims=True)
    gain = np.minimum(1, floor / (power + 1e-12))
    _, bed = signal.istft(z * gain, nperseg=512, noverlap=384)
    return np.ascontiguousarray(bed[:len(window)], dtype=np.float32)


def tag(x):
    yam, labels = model()
    cnn, classes_ = model(True)
    *_, background = space()
    x = np.asarray(x, dtype=np.float32)
    frames = []
    for offset in range(0, len(x), RATE * 24):
        chunk = x[offset : offset + RATE * 24]
        if len(chunk) < FRAME:
            chunk = np.pad(chunk, (0, FRAME - len(chunk)))
        frames.extend(yam.run(["output_0"], {"waveform": chunk})[0])
    frames = np.array(frames)
    windows = []
    for start in range(0, max(1, len(x) - RATE + 1), HOP):
        window = x[start : start + WINDOW]
        if len(window) < RATE:
            window = np.pad(window, (0, RATE - len(window)))
        windows.append((start, window))
    events = []
    for start, window in windows:
        a = start / RATE
        b = min(len(x), start + WINDOW) / RATE
        first, last = start // FRAME, max(start // FRAME + 1, (start + WINDOW - 2 * FRAME) // FRAME + 1)
        ymean = frames[first:last].mean(0) if len(frames[first:last]) else frames[-1]
        pscores = cnn.run(["clip_scores"], {"input_audio": window[None]})[0][0]
        fused, y, p = fuse(ymean, pscores)
        primary = describe(fused, y, p)
        back = describe(fused, y, p, background)
        # Separate only a sustained bed during speech on file uploads.
        # Masked estimates are never used in compare() or the claim engine.
        if len(x) >= RATE * 5 and primary["label"] in {"Speech", "Conversation", "Narration, monologue"}:
            bed = steady_background(window)
            if np.mean(bed**2) >= 1e-6:
                ambient_y = yam.run(["output_0"], {"waveform": bed})[0].mean(0)
                ambient_p = cnn.run(["clip_scores"], {"input_audio": bed[None]})[0][0]
                back = describe(*fuse(ambient_y, ambient_p), mask=background)
                back["filtered"] = True
            else:
                back = None
        yt, pt = top(ymean, labels), top(pscores, classes_)
        label, state = compare(yt, pt)
        if not np.any(window):
            primary.update(label="Silence", tier="silence")
            label, state = "Silence", "zero amplitude"
        elif np.mean(window**2) < 1e-6:
            primary.update(label="Silence", tier="silence")
            label, state = "Silence", "low energy"
        eligible = state == "agreed"
        hit = dict(
            label=label if eligible else primary["label"],
            state=state if not eligible else "agreed",
            tier=primary["tier"],
            eligible=eligible,
            start=round(a, 2),
            end=round(b, 2),
            score=yt[0]["score"] if eligible else primary["score"],
            guess=primary["guess"],
            alternatives=primary["alternatives"],
            background=back if back and back["label"] not in (UNKNOWN,primary["label"]) and label!="Silence" else None,
            yamnet=yt,
            panns=pt,
        )
        prev = events[-1] if events else None
        if prev and (prev.get("background") or {}).get("label") == (hit.get("background") or {}).get("label") and (prev["label"], prev["tier"], prev["eligible"]) == (hit["label"], hit["tier"], hit["eligible"]) and hit["start"] <= prev["end"]:
            prev["end"] = hit["end"]
            if hit["score"] > prev["score"]:
                for key in ("score", "alternatives", "yamnet", "panns", "guess"):
                    prev[key] = hit[key]
            if hit["background"] and (not prev["background"] or hit["background"]["score"] > prev["background"]["score"]):
                prev["background"] = hit["background"]
        else:
            events.append(hit)
    return events


def catalogue(events):
    """Every label detected, strongest first, with its occurrences."""
    found = {}
    for e in events:
        for item, role in ((e, "main"), (e.get("background"), "background")):
            if not item or item["label"] in (UNKNOWN, "Silence"):
                continue
            row = found.setdefault(item["label"], {"label": item["label"], "best": 0, "seconds": 0.0, "times": [], "tier": "low"})
            if item["score"] > row["best"]:
                row["best"] = item["score"]
                row["tier"] = item["tier"]
                row["alternatives"] = item.get("alternatives",[])
            row["seconds"] = round(row["seconds"] + e["end"] - e["start"], 2)
            row["times"].append({"start": e["start"], "end": e["end"], "score": item["score"], "role": role})

    return sorted(found.values(), key=lambda r: -r["best"])
