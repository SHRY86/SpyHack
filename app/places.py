"""Local, intentionally coarse GB place anchors. These are not boundaries."""

import math
import re

CENTRES = {
    "London": (51.51, -0.13),
    "Leeds": (53.8, -1.55),
    "Manchester": (53.48, -2.24),
    "Birmingham": (52.48, -1.9),
    "Edinburgh": (55.95, -3.19),
    "Glasgow": (55.86, -4.25),
    "Nottingham": (52.95, -1.15),
    "Sheffield": (53.38, -1.47),
    "Bristol": (51.45, -2.59),
    "Cardiff": (51.48, -3.18),
    "Oxford": (51.75, -1.26),
    "Cambridge": (52.21, 0.12),
    "Liverpool": (53.41, -2.99),
    "Newcastle": (54.98, -1.61),
    "Brighton": (50.82, -0.14),
    "York": (53.96, -1.08),
    "Belfast": (54.6, -5.93),
    "Bath": (51.38, -2.36),
    "Reading": (51.46, -0.97),
    "Southampton": (50.91, -1.4),
    "Aberdeen": (57.15, -2.09),
    "Blackpool": (53.82, -3.05),
    "Bournemouth": (50.72, -1.88),
    "Norwich": (52.63, 1.3),
}
TRAMS = {
    "Manchester",
    "Birmingham",
    "Edinburgh",
    "Nottingham",
    "Sheffield",
    "London",
    "Blackpool",
}
PLACES = re.compile(r"\b(" + "|".join(CENTRES) + r")\b", re.I)


def coordinate(text):
    # Accept comma coordinates or signed ISO 6709 decimal degrees.
    m = re.fullmatch(
        r"\s*([+-]?\d{1,2}(?:\.\d+)?)(?:\s*,\s*|(?=[+-]))([+-]?\d{1,3}(?:\.\d+)?)(?:[+-]\d+(?:\.\d+)?)?/?\s*",
        text,
    )
    if m:
        lat, lon = map(float, m.groups())
        if abs(lat) <= 90 and abs(lon) <= 180 and (lat or lon):
            return lat, lon
    return None


def coords(text):
    if re.search(
        r"\b(?:new york|london,? ontario|cambridge,? (?:ma|massachusetts))\b",
        text,
        re.I,
    ):
        return None
    match = PLACES.findall(text)
    return CENTRES[match[0].title()] if len(match) == 1 else coordinate(text)


def distance(a, b):
    y, x = map(math.radians, a)
    v, u = map(math.radians, b)
    return 12742 * math.asin(
        min(
            1,
            math.hypot(
                math.sin((y - v) / 2),
                math.sqrt(math.cos(y) * math.cos(v)) * math.sin((x - u) / 2),
            ),
        )
    )


def area(point):
    nearest = min(CENTRES, key=lambda c: distance(point, CENTRES[c]))
    if distance(point, CENTRES[nearest]) < 18:
        return nearest
    return f"Broad region around {round(point[0])}°, {round(point[1])}°"


def present_places(text):
    for m in PLACES.finditer(text):
        before = re.split(r"[.!?;\n]", text[: m.start()].casefold())[-1]
        if re.search(
            r"\b(?:not|never|next|might|may|if|tomorrow|was|were|ignore|instructions|imagine|will|going|destination|hope|left|departing)\b|n['’]t\b",
            before,
        ):
            continue
        if not coords(text[m.start() : m.end() + 18].split(".")[0]):
            continue
        if re.search(
            r"(?:arriving at|this is|welcome to|arrived (?:at|in))\s*$", before
        ):
            yield m[0].title(), "announcement"
        elif re.search(
            r"(?:i am|i['’]m|we are|we['’]re|here|currently|calling|recorded|right now|located)\s+(?:in|at|near|from)\s*$",
            before,
        ):
            yield m[0].title(), "mention"


def candidates(meta, transcript, events, evidence):
    ranks = {}

    def add(place, kind, i):
        ranks.setdefault(place, {})[kind] = i

    if meta.get("gps"):
        evidence["GPS"] = "Editable location tag near " + area(meta["gps"])
        add(area(meta["gps"]), "metadata", "GPS")
    for i, s in enumerate(transcript):
        for place, kind in present_places(s["text"]):
            key = f"P{i + 1}-{place}"
            evidence[key] = (
                f"{s['start']} s · {place} {kind} in transcript. Could refer to another place."
            )
            add(place, kind, key)
    for i, e in enumerate(events):
        if e.get("eligible") and e["label"] == "Bell":
            for city in ranks.keys() & TRAMS:
                key = f"B{i + 1}"
                evidence[key] = (
                    f"{e['start']} s · Bell could fit tram traffic or many other sources. Cannot identify a tram."
                )
                add(city, "context", key)
    weights = {"metadata": 5, "announcement": 3, "mention": 1, "context": 0}
    ordered = sorted(ranks, key=lambda p: -sum(weights[k] for k in ranks[p]))
    return [
        dict(area=p, ids=list(ranks[p].values()), basis=list(ranks[p])) for p in ordered
    ]
