"""Local post-analysis comparison. Print only aggregates, never reference or transcript text."""

import argparse
from pathlib import Path
import re

from app.media import analyse


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def edits(ref, hypothesis):
    prev = list(range(len(hypothesis) + 1))
    for i, a in enumerate(ref, 1):
        current = [i]
        for j, b in enumerate(hypothesis, 1):
            current.append(min(prev[j] + 1, current[-1] + 1, prev[j - 1] + int(a != b)))
        prev = current
    return prev[-1]


def run(path, demo=False, local_ai=False):
    with path.open("rb") as media:
        data = analyse(media, offline=True, local_ai=local_ai)
    rows = data["scam"]["claims"]
    kinds = {c["kind"] for c in rows if c["origin"] == "rules"}
    summary = dict(
        risk=data["scam"]["level"],
        speakers=[
            (s["label"], s["windows"], s["median"]) for s in data["voice"]["speakers"]
        ],
        location=data["place_time"]["status"],
        local_ai=data["sources"]["Local AI"].startswith("Ran locally"),
        rules=sorted(kinds),
    )
    if demo:
        ref = words(Path("docs/demo/script.txt").read_text())
        hyp = words(" ".join(r["text"] for r in data["transcript"]))
        summary.update(word_edits=edits(ref, hyp), reference_words=len(ref))
    print(summary, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--local-ai", action="store_true")
    p.add_argument("--controls", type=Path, nargs="*", default=[])
    args = p.parse_args()
    for demo in sorted(Path("recordings").glob("call*.*")):
        if demo.stem in {"call", "call_synthetic"} and demo.suffix.lower() in {
            ".m4a",
            ".mp3",
            ".wav",
            ".flac",
            ".ogg",
        }:
            run(demo, True, args.local_ai)
    for control in args.controls:
        run(control, local_ai=args.local_ai)
