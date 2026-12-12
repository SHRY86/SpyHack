import csv
from functools import cache
import numpy as np
import onnxruntime as ort


@cache
def model():
    config = ort.SessionOptions()
    config.intra_op_num_threads = 4
    session = ort.InferenceSession(
        "models/yamnet.onnx", config, providers=["CPUExecutionProvider"]
    )
    with open("models/yamnet_class_map.csv") as f:
        names = [r["display_name"] for r in csv.DictReader(f)]
    return session, names


def tag(x):
    session, names = model()
    found = {}
    events = []
    for offset in range(0, len(x), 16000 * 24):
        chunk = x[offset : offset + 16000 * 24]
        scores = session.run(["output_0"], {"waveform": chunk})[0]
        for i, row in enumerate(scores):
            t = round(offset / 16000 + i * 0.48, 2)
            end = round(min(len(x) / 16000, t + 0.96), 2)
            if end <= t:
                continue
            for k in sorted(
                np.argpartition(row, -2)[-2:], key=row.__getitem__, reverse=True
            ):
                if row[k] < 0.35:
                    continue
                label = names[k]
                score = round(float(row[k]), 3)
                prev = found.get(label)
                if prev and t <= prev["end"]:
                    prev.update(end=end, score=max(score, prev["score"]))
                else:
                    found[label] = dict(label=label, start=t, end=end, score=score)
                    events.append(found[label])
    return events
