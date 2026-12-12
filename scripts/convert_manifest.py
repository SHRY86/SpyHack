"""Lossless private conversion. Ground truth stays separate from claim inputs."""

import json
from pathlib import Path


def convert(src, dst):
    rows = []
    for item in json.loads(src.read_text())["recordings"]:
        observations = item["claims"]
        public = [c["text"] for c in observations if "FILL" not in c["text"].upper()]
        rows.append(
            {
                "file": item["file"],
                "split": item["split"],
                "claims": {"notes": ". ".join(public)},
                "expected": {},
                "ground_truth": item,
            }
        )
    with dst.open("x") as handle:
        json.dump(rows, handle, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    convert(Path("recordings/manifest.example.json"), Path("recordings/manifest.json"))
