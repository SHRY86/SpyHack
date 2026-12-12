"""Run the synthetic-voice detector on local files and degraded copies.

Usage: .venv/bin/python -m scripts.voice_eval OUTDIR label=path[:seconds] ...
label must start with "human" or "synthetic" (the known truth). Degraded copies use the
system ffmpeg and stay in OUTDIR. Prints one row per file and condition, raw.
The threshold is the upstream 0.5 and is never tuned here.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from app import voice
from app.media import decode

CONDITIONS = {
    "original": None,
    "mp3_32k": ["-ac", "1", "-ar", "16000", "-b:a", "32k", "{out}.mp3"],
    "opus_16k": ["-ac", "1", "-ar", "16000", "-c:a", "libopus", "-b:a", "16k", "{out}.ogg"],
    "phone_8k_mulaw": ["-ac", "1", "-af", "highpass=f=300,lowpass=f=3400", "-ar", "8000", "-c:a", "pcm_mulaw", "{out}.wav"],
}


def variant(src, seconds, cond, outdir, stem):
    args = CONDITIONS[cond]
    trim = ["-t", str(seconds)] if seconds else []
    if args is None and not seconds:
        return src
    if args is None:
        args = ["-ac", "1", "-ar", "16000", "{out}.wav"]
    target = args[-1].format(out=str(Path(outdir) / f"{stem}_{cond}"))
    from imageio_ffmpeg import get_ffmpeg_exe

    cmd = [get_ffmpeg_exe(), "-nostdin", "-loglevel", "error", "-y", "-i", str(src), *trim, *args[:-1], target]
    subprocess.run(cmd, check=True)
    return target


def main(outdir, items):
    Path(outdir).mkdir(parents=True, exist_ok=True)
    rows = []
    for item in items:
        label, spec = item.split("=", 1)
        path, _, seconds = spec.partition(":")
        truth = "synthetic" if label.startswith("synthetic") else "human"
        for cond in CONDITIONS:
            f = variant(path, seconds, cond, outdir, label)
            with open(f, "rb") as stream:
                x, _ = decode(stream)
            r = voice.analyse(np.asarray(x))
            scores = [w["p_fake"] for w in r["timeline"]]
            row = dict(
                file=label,
                truth=truth,
                condition=cond,
                windows=len(scores),
                median=round(float(np.median(scores)), 3) if scores else None,
                share_fake=round(float(np.mean(np.array(scores) >= 0.5)), 3) if scores else None,
                result=r["overall"],
            )
            rows.append(row)
            print(json.dumps(row))
    Path(outdir, "voice_eval.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
