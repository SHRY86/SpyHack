"""Deterministic evaluation. Do not tune on the held-out split."""

import argparse
import json
import io
import time
from datetime import timedelta
from pathlib import Path
import av
import numpy as np
from scipy.signal import butter, sosfilt
from app.grid import reference, search
from app.enf import extract
from app.media import RATE, analyse, decode
from app.claims import Claims, verdicts
from app.review import review


def compressed(x):
    out = io.BytesIO()
    with av.open(out, "w", format="mp3") as container:
        stream = container.add_stream("libmp3lame", rate=RATE)
        stream.layout = "mono"
        stream.bit_rate = 48000
        for start in range(0, len(x), RATE):
            frame = av.AudioFrame.from_ndarray(
                (x[None, start : start + RATE] * 32767).astype("<i2"),
                format="s16",
                layout="mono",
            )
            frame.sample_rate = RATE
            container.mux(stream.encode(frame))
        container.mux(stream.encode())
    return decode(out.getvalue())[0]


def scenarios(start):
    _, hz = reference()
    rng = np.random.default_rng(start)

    def tone(i, h=1):
        return np.sin(
            np.cumsum(np.repeat(hz[i : i + 120], RATE)) * 2 * np.pi * h / RATE
        )

    hum = tone(start)
    noise = rng.normal(0, 0.015, len(hum))
    clean = 0.08 * hum + noise
    yield "clean", clean, start, "SUPPORTED"
    yield "noise", 0.003 * hum + noise, start, "SUPPORTED"
    yield "mp3", compressed(clean), start, "SUPPORTED"
    yield "wrong", clean, start + 540, "CONTRADICTED"
    yield "harmonic", 0.06 * tone(start, 2) + noise, start, "SUPPORTED"
    yield (
        "phone",
        sosfilt(butter(8, [300, 3400], fs=RATE, btype="bandpass", output="sos"), clean),
        start,
        "CAN'T TELL",
    )
    yield "short", clean[: 20 * RATE], start, "CAN'T TELL"
    yield "none", noise, start, "CAN'T TELL"
    yield (
        "fixed",
        0.06 * np.sin(2 * np.pi * 50 * np.arange(len(clean)) / RATE) + noise,
        start,
        "CAN'T TELL",
    )
    yield "mixed", 0.03 * hum + 0.14 * tone(start + 700, 2) + noise, start, "CAN'T TELL"
    joined = clean.copy()
    joined[60 * RATE :] = 0.08 * tone(start + 700)[60 * RATE :] + noise[60 * RATE :]
    joined[60 * RATE] += 0.55
    yield "splice", joined, start, "CAN'T TELL"


def synthetic(split):
    rows = []
    for start in (
        [2000, 3600, 5300] if split == "tune" else [13000, 14900, 17200, 18900]
    ):
        for name, x, claim, expected in scenarios(start):
            t = time.perf_counter()
            h = extract(x)
            utc = reference()[0] + timedelta(seconds=claim)
            match = search(h, utc, reference())
            v = verdicts(Claims(when=utc.strftime("%Y-%m-%dT%H:%M:%S")), [], match)[0]
            rows.append(
                dict(
                    start=start,
                    name=name,
                    expected=expected,
                    actual=v["status"],
                    ms=round((time.perf_counter() - t) * 1000, 2),
                    jumps=len(review(x, {}, Claims())),
                )
            )
    return rows


def real(path, split):
    rows = []
    for item in json.loads(path.read_text()):
        if item["split"] != split:
            continue
        media = (path.parent / item["file"]).resolve()
        if not media.is_relative_to(path.parent.resolve()):
            raise ValueError("Outside manifest folder")
        result = analyse(media.read_bytes(), Claims(**item["claims"]))
        for v in result["verdicts"]:
            if v["source"] != v["field"] or v["field"] not in item["expected"]:
                continue
            rows.append(
                dict(
                    name=item["file"] + "/" + v["field"],
                    expected=item["expected"][v["field"]],
                    actual=v["status"],
                )
            )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["tune", "heldout"], default="tune")
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    if args.manifest and any(
        "ground_truth" in item for item in json.loads(args.manifest.read_text())
    ):
        from scripts.field import run

        run(args.manifest, args.split)
        raise SystemExit(0)
    rows = real(args.manifest, args.split) if args.manifest else synthetic(args.split)
    for row in rows:
        if row["expected"] != row["actual"]:
            print(row)
    print(
        "Total",
        len(rows),
        "correct",
        sum(r["expected"] == r["actual"] for r in rows),
        "false contradictions",
        sum(
            r["actual"] == "CONTRADICTED" and r["expected"] != "CONTRADICTED"
            for r in rows
        ),
    )
    if not args.manifest:
        print(
            "median ENF ms",
            np.median([r["ms"] for r in rows]),
            "splice hits",
            sum(r["name"] == "splice" and r["jumps"] > 0 for r in rows),
            "other jump flags",
            sum(r["name"] != "splice" and r["jumps"] > 0 for r in rows),
        )
