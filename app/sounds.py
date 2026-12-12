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


def tag(x):
    yam, labels = model()
    cnn, classes = model(True)
    events = []
    # PANNs supplies context, YAMNet supplies local frame boundaries.
    for offset in range(0, len(x), RATE * 24):
        chunk = x[offset : offset + RATE * 24]
        rows = yam.run(["output_0"], {"waveform": chunk})[0]
        block = -1
        for i, row in enumerate(rows):
            sample = i * 7680
            start = round((offset + sample) / RATE, 2)
            end = round(min(len(x) / RATE, start + 0.96), 2)
            if end <= start:
                continue
            b = sample // (RATE * 4)
            if b != block:
                block = b
                window = chunk[b * RATE * 4 : (b + 1) * RATE * 4]
                if len(window) < RATE:
                    window = np.pad(window, (0, RATE - len(window)))
                other = top(
                    cnn.run(
                        ["clip_scores"],
                        {"input_audio": window[None].astype(np.float32)},
                    )[0][0],
                    classes,
                )
            primary = top(row, labels)
            label, state = compare(primary, other)
            frame = chunk[sample : sample + 15360]
            if not np.any(frame):
                label, state = "Silence", "zero amplitude"
            elif np.mean(frame**2) < 1e-6:
                label, state = "Silence", "low energy"
            hit = dict(
                label=label,
                state=state,
                eligible=state == "agreed",
                start=start,
                end=end,
                score=primary[0]["score"],
                yamnet=primary,
                panns=other,
            )
            if (
                events
                and (events[-1]["label"], events[-1]["state"]) == (label, state)
                and (label != UNKNOWN or end - events[-1]["start"] <= 4)
            ):
                prev = events[-1]
                if hit["score"] > prev["score"]:
                    hit["start"] = prev["start"]
                    events[-1] = hit
                else:
                    prev["end"] = end
            else:
                events.append(hit)
    return events
