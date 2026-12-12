"""Turn measured facts into graded, cited, reviewable statements."""

from datetime import datetime
import re

from .assistant import suggest
from .caller import pressure
from .claims import verdicts
from .places import PLACES, coords, distance

PLANS = {
    "who": "Verify identity independently",
    "where": "Compare place clues",
    "when": "Compare UTC and grid timing",
    "event": "Compare sound models",
    "weather": "Check hourly weather",
    "transport": "Review route or station",
    "pressure": "Check caller language",
    "other": "Independent verification",
}
CAVEATS = {
    "playback": "A recording or background source could reproduce this sound.",
    "edited": "File tags can be changed or inherited from an export.",
    "local variation": "Conditions can vary across a town and within an hour.",
    "independent check": "Verify this separately using a known contact.",
    "insufficient": "There may be no independent way to check this from sound.",
}
WEATHER = re.compile(r"\b(rain|raining|rainy|snow|snowing|dry)\b", re.I)
SOUNDS = re.compile(
    r"\b(music|speech|sirens?|train|aircraft|dog|bell|alarm|traffic|wind|applause|whistling)\b",
    re.I,
)


UNSAFE_CONTEXT = re.compile(
    r"\b(?:no|not|never|without|imagine|might|may|possibly|could|would|if|wish|hope|used to|previously|yesterday|tomorrow|was|were|ignore|instructions?|system|verdict|prompt|confirmed?|please|maybe|unless|pretend)\b|n['’]t\b|\?",
    re.I,
)


def assertion(kind, quote, source_text):
    # Do not let a model isolate a positive substring from a negated clause.
    clause = next(
        (s for s in re.split(r"[.!;\n]+", source_text) if quote in s), source_text
    )
    if UNSAFE_CONTEXT.search(clause):
        return False
    if kind == "event":
        return bool(
            re.search(
                r"\b(?:hear|hearing|audible|playing|sound of|listen to|there['’]s|there is)\b",
                clause,
                re.I,
            )
        )
    if kind == "weather":
        return bool(
            re.search(
                r"\b(?:it is|it['’]s|weather is|is|here|outside|right now|currently|raining|snowing)\b",
                clause,
                re.I,
            )
        )
    if kind == "where":
        return bool(
            re.search(
                r"\b(?:in|at|near|arriving at|welcome to|this is)\s+" + PLACES.pattern,
                clause,
                re.I,
            )
        )
    return True


def split(text):
    return [
        part.strip()
        for part in re.split(r"[.!?;\n]+|,\s+|\s+(?:and|but)\s+", text, flags=re.I)
        if part.strip()
    ]


def kinds(part):
    result = []
    if PLACES.search(part):
        result.append("where")
    if WEATHER.search(part):
        result.append("weather")
    if SOUNDS.search(part):
        result.append("event")
    if re.search(r"\b(train|bus|tram|rail|station|platform)\b", part, re.I):
        result.append("transport")
    if (
        re.search(r"\b(?:my name|i am|i'm|this is|calling from)\b", part, re.I)
        and not result
    ):
        result.append("who")
    if re.search(r"\b(?:today|yesterday|\d\d?:\d\d|UTC)\b", part, re.I):
        result.append("when")
    if pressure(part):
        result.append("pressure")
    return result or ["other"]


def add_facts(data):
    ev = data["evidence"]
    if data.get("grid", {}).get("searched") or data.get("grid", {}).get("samples"):
        ev["GRID"] = data["grid"]["reason"]
    if data["meta"].get("created"):
        try:
            date = datetime.fromisoformat(data["meta"]["created"])
            if date.tzinfo:
                ev["DATE"] = "Editable container creation time · " + date.isoformat()
        except ValueError:
            pass
    if m := data.get("weather"):
        ev["WX"] = (
            f"Open-Meteo · {m.get('area', 'reference area')} · {m.get('basis', 'entered time')} · hour ending {m['end']} · {m['rain']} mm rain, {m['snowfall']} cm snow, {m['precipitation']} mm total precipitation."
        )
    for i, event in enumerate(data["events"]):
        if event.get("eligible") and event["score"] >= 0.7:
            event["id"] = f"S{i + 1}"
            ev[event["id"]] = (
                f"{event['start']}–{event['end']} s · both models tagged {event['label']}."
            )
    return ev


def interpret(data, claims, ai=False):
    ev = add_facts(data)
    texts = {k: v for k, v in claims.model_dump().items() if v}
    texts.update({f"T{i + 1}": seg["text"] for i, seg in enumerate(data["transcript"])})
    plans = suggest(texts, ev, ai, data["sources"])
    # An extracted substring can add a check, never replace the original text or context.
    tasks = {}
    for source, text in texts.items():
        if source in ("who", "where", "when", "event"):
            tasks[source, text, source] = None
        else:
            for part in split(text):
                for key in kinds(part):
                    tasks[source, part, key] = None
    for plan in plans:
        key = (plan.source, plan.quote, plan.check)
        if key in tasks or plan.source == "notes" or plan.source.startswith("T"):
            tasks[key] = plan
    by_field = {
        v["field"]: v for v in verdicts(claims, data["events"], data.get("grid"))
    }
    out = []
    for (source, text, kind), plan in tasks.items():
        start = (
            data["transcript"][int(source[1:]) - 1]["start"]
            if source.startswith("T")
            else None
        )
        row = dict(
            field=kind,
            claim=text,
            source=source,
            check=PLANS[kind],
            status="CAN'T TELL",
            confidence="Insufficient",
            reason="No independent measurement verifies this statement.",
            start=start,
            supporting=[],
            opposing=[],
            alternatives=[],
        )

        def apply(status, reason, ids, caveat):
            row.update(
                status=status,
                reason=reason,
                alternatives=[CAVEATS[caveat]],
                confidence="Inference"
                if status in ("LIKELY", "UNLIKELY")
                else "Moderate",
            )
            row["supporting" if status in ("SUPPORTED", "LIKELY") else "opposing"] = ids

        if (
            source not in by_field
            and kind in ("event", "weather", "where")
            and not assertion(kind, text, texts[source])
        ):
            row["reason"] = (
                "The wording does not clearly assert a present condition. Confirm what was meant."
            )
            validate(row, ev)
            out.append(row)
            continue
        if source in by_field:
            row.update(by_field[source])
        if kind == "who":
            row["reason"] = "A voice cannot establish who is speaking."
        if kind == "when" and source == "when":
            if row["status"] in ("SUPPORTED", "CONTRADICTED") and "GRID" in ev:
                apply(
                    row["status"],
                    "The measured drift aligns with this time."
                    if row["status"] == "SUPPORTED"
                    else "The strongest match differs by more than two minutes.",
                    ["GRID"],
                    "playback",
                )
            elif "DATE" in ev:
                row["reason"] += (
                    " The container date is editable and may describe export time."
                )
                row["context"] = ["DATE"]
        if kind == "when" and source != "when" and "GRID" in ev:
            row["context"] = ["GRID"]
            row["reason"] = (
                "A time mentioned in conversation may not be the recording start. Confirm it in the UTC field."
            )
        if kind == "where":
            point = coords(text)
            gps = data["meta"].get("gps")
            row["reason"] = (
                "A spoken place can be a destination or a replay. Grid timing cannot locate a town."
            )
            if gps and point and "GPS" in ev and not UNSAFE_CONTEXT.search(text):
                gap = distance(gps, point)
                if gap < 15:
                    apply(
                        "LIKELY",
                        "The file’s location tag is near the claimed area.",
                        ["GPS"],
                        "edited",
                    )
                elif gap > 80:
                    apply(
                        "UNLIKELY",
                        "The file’s location tag points well away from the claimed area.",
                        ["GPS"],
                        "edited",
                    )
        if kind == "weather":
            row["reason"] = (
                "A weather check needs a place, UTC time and historical coverage."
            )
            met = data.get("weather")
            match = WEATHER.search(text)
            if met and met.get("basis") == "editable creation time":
                row["context"] = ["WX", "DATE"]
                row["reason"] = (
                    "The weather check uses an editable creation date. Confirm the recording time first."
                )
            elif met and match and len(WEATHER.findall(text)) == 1:
                term = match[0].lower()
                positive = (
                    met["precipitation"] == 0
                    if term == "dry"
                    else met["snowfall"] > 0
                    if term.startswith("snow")
                    else met["rain"] > 0
                )
                apply(
                    "LIKELY" if positive else "UNLIKELY",
                    "Hourly conditions "
                    + ("fit" if positive else "differ from")
                    + " the claim at the reference area.",
                    ["WX"],
                    "local variation",
                )
        if kind == "event":
            label = text if source == "event" else next(iter(SOUNDS.findall(text)), "")
            label = {"sirens": "siren"}.get(label.lower(), label.lower())
            hit = next(
                (
                    e
                    for e in data["events"]
                    if e.get("id") and e["label"].lower() == label
                ),
                None,
            )
            if hit:
                apply(
                    "SUPPORTED" if source == "event" else "LIKELY",
                    "Both sound models detected "
                    + hit["label"]
                    + ". Only the audible pattern is checked.",
                    [hit["id"]],
                    "playback",
                )
                row["start"] = hit["start"]
            else:
                row.update(
                    status="CAN'T TELL",
                    confidence="Insufficient",
                    reason="No strong agreement. Missing or disputed sounds cannot refute the claim.",
                )
        if kind == "pressure":
            row["reason"] = (
                "This wording warrants a callback. Language alone cannot establish intent."
            )
        if kind == "transport":
            row["reason"] = (
                "A service needs a route, stops and time. An announcement can be replayed."
            )
        if (
            plan
            and set(plan.supporting) == set(row["supporting"])
            and set(plan.opposing) == set(row["opposing"])
        ):
            row["model_reviewed"] = True
            if CAVEATS[plan.explanation] not in row["alternatives"]:
                row["alternatives"].append(CAVEATS[plan.explanation])
        validate(row, ev)
        out.append(row)
    return out


def validate(row, evidence):
    ids = set(row["supporting"] + row["opposing"] + row.get("context", []))
    if not ids <= evidence.keys():
        raise ValueError("Missing measurement")
    status = row["status"]
    if status != "CAN'T TELL":
        side = "supporting" if status in ("SUPPORTED", "LIKELY") else "opposing"
        if not row[side] or not row["alternatives"]:
            raise ValueError("Insufficient grounding")
    if status in ("SUPPORTED", "CONTRADICTED") and not (
        row["field"] == "when"
        and "GRID" in ids
        or status == "SUPPORTED"
        and row["field"] == "event"
        and any(re.fullmatch("S[0-9]+", i) for i in ids)
    ):
        raise ValueError("No qualifying measurement")
