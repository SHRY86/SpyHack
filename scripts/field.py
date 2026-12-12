"""Local development evaluation. Only assertions and media enter analysis."""

import argparse
from collections import Counter
import json
from pathlib import Path
from app.media import analyse
from app.claims import Claims
from app.places import area, coords


def score(result, annotations):
    counts = Counter(files=1)
    for c in annotations.get("claims", []):
        true = c["truth"]
        if "FILL" in c["text"].upper():
            counts["incomplete"] += 1
            continue
        counts["true" if true else "false"] += 1
        rows = [
            v
            for v in result["verdicts"]
            if v["source"] == "notes"
            and v["claim"].casefold().strip(". ") == c["text"].casefold().strip(". ")
        ]
        statuses = {r["status"] for r in rows}
        counts["abstained"] += int(not (statuses - {"CAN'T TELL"}))
        counts["wrong_contradiction"] += int(true and "CONTRADICTED" in statuses)
        counts["false_support"] += int(
            not true and bool(statuses & {"SUPPORTED", "LIKELY"})
        )
    truth = annotations.get("place", "")
    point = coords(truth) if "FILL" not in truth.upper() else None
    counts["areas"] += len(result["areas"])
    if point:
        counts["area_truth_files"] += 1
        counts["wrong_areas"] += sum(a["area"] != area(point) for a in result["areas"])
    return counts


def run(path, split):
    summary = Counter()
    for i, row in enumerate(json.loads(path.read_text())):
        if row["split"] != split:
            continue
        file = (path.parent / row["file"]).resolve()
        if not file.is_relative_to(path.parent.resolve()):
            raise ValueError("Invalid path")
        with file.open("rb") as f:
            result = analyse(f, Claims(**row["claims"]))
        summary.update(score(result, row["ground_truth"]))
        hits = Counter(e["label"] for e in result["events"] if e["eligible"])
        names = Counter(e["yamnet"][0]["label"] for e in result["events"])
        other = Counter(e["panns"][0]["label"] for e in result["events"])
        print(
            i,
            round(result["meta"]["seconds"]),
            hits.most_common(6),
            names.most_common(5),
            other.most_common(5),
            flush=True,
        )
    print(dict(summary))
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split", default="tune")
    p.add_argument("--manifest", type=Path, default=Path("recordings/manifest.json"))
    args = p.parse_args()
    run(args.manifest, args.split)
