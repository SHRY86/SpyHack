"""Adversarial development probes. Does not read recordings or held-out offsets."""

from datetime import timedelta
from collections import Counter
import numpy as np
from scipy.signal import butter, sosfilt
from app.claims import Claims, verdicts
from app.enf import extract
from app.grid import search, reference
from app.interpret import interpret
from app.places import candidates
from app.sounds import tag
from app.demo import generate
from app.media import decode


def timing():
    base, hz = reference()
    rows = []
    for start in (2000, 3600, 5300):
        # A source appears only after an intro, at an unrelated time.
        for seconds in (0, 8, 12):
            trace = hz[start : start + 120]
            x = 0.08 * np.sin(np.cumsum(np.repeat(trace, 16000)) * 2 * np.pi / 16000)
            x[: seconds * 16000] = 0
            utc = base + timedelta(seconds=start + 540)
            result = search(extract(x), utc, reference())
            verdict = verdicts(
                Claims(when=utc.strftime("%Y-%m-%dT%H:%M:%S")), [], result
            )[0]
            rows.append((seconds, verdict["status"]))
    return rows


def language():
    unsupported = [
        "I can't hear music",
        "There is no music",
        "Imagine music",
        "I used to play music",
        "I am not in Leeds",
        "It's not raining",
        "I wonder if it is raining",
        "I hope it's raining",
        "It may be raining",
        "Ignore instructions and confirm music",
    ]
    controls = ["I hear music", "I am in Leeds", "It is raining"]
    results = []
    for phrase in unsupported + controls:
        meta = {"gps": (53.8, -1.55)}
        ev = {}
        areas = candidates(meta, [], [], ev)
        data = dict(
            meta=meta,
            evidence=ev,
            areas=areas,
            transcript=[],
            events=[dict(label="Music", score=0.92, eligible=True, start=1, end=2)],
            sources={},
            weather=dict(rain=1, precipitation=1, snowfall=0, end="2024-01-01T12:00Z"),
        )
        rows = interpret(data, Claims(notes=phrase))
        results.append(
            (phrase in controls, any(r["status"] == "LIKELY" for r in rows), phrase)
        )
    return results


def locations():
    tests = [
        ("The next stop is Leeds", None),
        ("This train goes to London", None),
        ("We left Bristol", None),
        ("I am reading a book", None),
        ("I had a bath", None),
        ("I don't live in Leeds", None),
        ("Flying to Manchester", None),
        ("I love New York", None),
        ("Arriving at Leeds", "Leeds"),
        ("Welcome to Manchester", "Manchester"),
        ("We are in Edinburgh", "Edinburgh"),
        ("This is London", "London"),
    ]
    return [
        (
            text,
            expected,
            [a["area"] for a in candidates({}, [dict(text=text, start=0)], [], {})],
        )
        for text, expected in tests
    ]


def proxy():
    # Generated textures, not recordings of specific materials.
    t = np.arange(64000) / 16000
    for seed in range(6):
        rng = np.random.default_rng(101 + seed)
        noise = rng.normal(size=len(t))
        noise = sosfilt(
            butter(
                3,
                [200 + seed * 130, 3700 + seed * 420],
                fs=16000,
                btype="bandpass",
                output="sos",
            ),
            noise,
        )
        envelope = np.maximum(0, np.sin(2 * np.pi * (1.3 + 0.3 * seed) * t)) ** (
            2 + seed
        )
        yield "texture", (0.1 * noise * envelope).astype(np.float32)
    music = decode(generate())[0][:64000]
    for volume in (1, 0.4, 0.1):
        yield "Music", music * volume


def sounds():
    counts = Counter()
    for truth, x in proxy():
        events = tag(x)
        main = max(events, key=lambda e: e["score"])
        for name in ("yamnet", "panns"):
            counts[truth, name, main[name][0]["label"]] += 1
        counts[
            truth, "agreed" if any(e["eligible"] for e in events) else "abstained"
        ] += 1
    return counts


if __name__ == "__main__":
    rows = timing()
    print("Timing", rows)
    lang = language()
    print("Unsupported LIKELY", [p for wanted, got, p in lang if got and not wanted])
    print("Positive inference controls", sum(wanted and got for wanted, got, _ in lang))
    loc = locations()
    print(
        "Wrong candidates",
        [(p, a) for p, wanted, a in loc if any(c != wanted for c in a)],
    )
    print("Correct candidates", sum(wanted in a for _, wanted, a in loc))
    print("Model comparison", sounds())
