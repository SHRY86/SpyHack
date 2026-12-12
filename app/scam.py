"""Scam risk, claim findings and directives from a transcript.

General rules only: no filenames, hashes or script text. Findings may cite official
guidance (data/guidance.json). A model may add claims later, but these rules always run
so critical signs survive a model failure.
"""

import json
import re
from functools import cache
from pathlib import Path

FINDINGS = ("FALSE", "MISLEADING", "UNVERIFIED", "CONSISTENT")
BANKS = (
    "hsbc|barclays|lloyds|natwest|santander|nationwide|halifax|monzo|starling|tsb|"
    "rbs|royal bank of scotland|metro bank|virgin money|first direct|co-?op(?:erative)? bank|"
    "bank of scotland|revolut|chase"
)
CODE = (
    r"(?:one[- ]?time[- ]?)?(?:pass[- ]?code|passcode|pass[- ]?word|password|"
    r"security code|verification code|otp|o\.t\.p\.?|pin(?: number)?|code)"
)
NEGATION = re.compile(
    r"\b(?:never|not|no one|nobody|won'?t|don'?t|do not|will not|wouldn'?t|cannot|can'?t)\b|n['’]t\b",
    re.I,
)


def rx(pattern):
    return re.compile(pattern, re.I)


# kind: (finding, weight, severity, sources, reason, patterns)
RULES = {
    "code_request": dict(
        label="Asks for a one-time passcode",
        finding="FALSE",
        weight=10,
        critical=True,
        guarded=True,
        sources=["hsbc"],
        reason="Banks say they will never ask you to share a one-time passcode. Anyone who asks for it can use it to take money.",
        patterns=[
            rx(r"\b(?:read|tell|give|share|confirm|repeat|provide|forward)\b[^.?!]{0,30}\b" + CODE + r"\b"),
            rx(r"\bsend (?:me|us) (?:the |your |that )?" + CODE + r"\b"),
            rx(r"\b(?:i|we)\s+(?:will\s+|just\s+|still\s+)?(?:need|require|must have|have to have)\b[^.?!]{0,20}\b" + CODE + r"\b"),
            rx(r"\b(?:what(?:'s| is)|can i (?:have|get))\b[^.?!]{0,15}\b" + CODE + r"\b"),
        ],
    ),
    "code_readout": dict(
        label="Asks you to read out a code",
        finding="FALSE",
        weight=10,
        critical=True,
        guarded=True,
        context=rx(r"\b" + CODE + r"\b"),
        sources=["hsbc"],
        reason="This follows a passcode being sent. Banks say they will never ask you to share a one-time passcode.",
        patterns=[rx(r"\b(?:read|say)\s+(?:it|that|them)\s+(?:out|back|to me)\b"), rx(r"\btell me (?:what it says|the (?:digits|numbers))\b")],
    ),
    "warning_dismissal": dict(
        label="Dismisses the 'do not share' warning",
        finding="FALSE",
        weight=10,
        critical=True,
        sources=["hsbc"],
        reason="The warning in the text message applies to everyone, including callers who say they are from the bank. Calling it a disclaimer for the public is false.",
        patterns=[
            rx(r"\bdisclaimer\b"),
            rx(r"\b(?:ignore|disregard|don'?t worry about|never mind)\s+(?:that|the|this)\s+(?:message|warning|text|bit)\b"),
            rx(r"\b(?:message|warning|text)\b[^.?!]{0,20}\b(?:for|meant for)\s+(?:the public|everyone else|other people|customers)\b"),
            rx(r"\b(?:doesn'?t|does not)\s+apply\s+(?:to (?:you|us|me|this)|here)\b"),
        ],
    ),
    "payment_request": dict(
        label="Requests payment",
        finding="UNVERIFIED",
        guarded=True,
        weight=3,
        reason="Pause before paying. Check the request independently using a trusted number.",
        sources=["takefive"],
        patterns=[rx(r"\b(?:pay (?:me |us )?(?:now|immediately)|(?:send|transfer|wire) (?:me |us |the )?(?:money|funds|cash)|make (?:a|the) payment (?:now|immediately))\b")],
    ),
    "safe_account": dict(
        label="Asks you to move money",
        finding="FALSE",
        weight=10,
        critical=True,
        guarded=True,
        sources=["hsbc"],
        reason="Banks say they will never ask you to transfer money, including to a 'safe' account.",
        patterns=[
            rx(r"\bsafe account\b"),
            rx(r"\b(?:transfer|move|send)\b[^.?!]{0,25}\b(?:money|funds|savings|balance)\b[^.?!]{0,30}\b(?:to|into)\b"),
            rx(r"\b(?:gift cards?|bitcoin|crypto(?:currency)?)\b"),
        ],
    ),
    "countdown": dict(
        label="Countdown pressure",
        finding="MISLEADING",
        weight=3,
        sources=["stopscams159"],
        reason="A tight deadline is a pressure tactic. You can hang up and reach your real bank on 159 before anything 'clears'.",
        patterns=[
            rx(r"\b(?:less than|within|in the next|only (?:have |got )?)\s*(?:\w+\s+){0,2}(?:seconds?|minutes?)\b"),
            rx(r"\b(?:before|or)\s+(?:the\s+)?(?:funds|money|payment)\b[^.?!]{0,30}\b(?:leave|clear|go|lost)\b"),
            rx(r"\bwill (?:clear|go through|be lost)\b"),
            rx(r"\b(?:act now|immediately|urgent(?:ly)?|hurry)\b"),
        ],
    ),
    "secrecy": dict(
        label="Asks for secrecy",
        finding="MISLEADING",
        weight=3,
        guarded=False,
        sources=["takefive"],
        reason="Being told to keep a call secret, or not to speak to branch staff, is a common scam instruction.",
        patterns=[
            rx(r"\b(?:don'?t|do not) (?:tell|speak to|talk to|mention)\b"),
            rx(r"\bkeep (?:this|it) (?:between|to yourself|secret|confidential)\b"),
        ],
    ),
    "remote_access": dict(
        label="Asks for remote access",
        finding="MISLEADING",
        weight=4,
        sources=["takefive"],
        reason="Remote access apps let a caller see or control your banking. Refuse and hang up.",
        patterns=[rx(r"\b(?:anydesk|teamviewer|quick ?support|remote access|screen ?shar\w*)\b")],
    ),
    "bank_identity": dict(
        label="Claims to be from a bank",
        finding="UNVERIFIED",
        weight=1,
        sources=["ofcom_spoofing"],
        reason="The caller's identity cannot be checked from the call. Caller ID can be faked. Verify by calling 159 or the number on your card.",
        patterns=[
            rx(r"\b(?:calling|ringing|phoning)\s+(?:you\s+)?from\b[^.?!]{0,50}\b(?:" + BANKS + r"|bank|fraud|security)\b"),
            rx(r"\b(?:fraud|security)\s+(?:protection\s+|prevention\s+)?(?:team|department)\b"),
            rx(r"\bthis is\b[^.?!]{0,20}\b(?:" + BANKS + r")\b"),
        ],
    ),
    "authority": dict(
        label="Self-declared authority",
        finding="MISLEADING",
        weight=2,
        sources=["ofcom_spoofing"],
        reason="Calling yourself 'verified' proves nothing. It is said to make an unsafe request sound acceptable.",
        patterns=[rx(r"\b(?:verified|certified|authori[sz]ed|official|senior)\s+(?:security\s+|fraud\s+)?(?:specialist|officer|agent|investigator|advis[eo]r|expert)\b")],
    ),
    "recorded_line": dict(
        label="Recorded-line reassurance",
        finding="MISLEADING",
        weight=1,
        sources=["ofcom_spoofing"],
        reason="Saying the line is recorded gives no proof of identity. Anyone can say it, and it is used to sound official.",
        patterns=[rx(r"\b(?:on a|this is a|from a)\s+recorded line\b"), rx(r"\brecorded line\b")],
    ),
    "card_cloned": dict(
        label="Fraud-alert story",
        finding="UNVERIFIED",
        weight=1,
        sources=["stopscams159"],
        reason="This cannot be checked from the call. Fake fraud alerts are used to create urgency. Check your banking app or call 159.",
        patterns=[
            rx(r"\b(?:cloned|compromised|skimmed|hacked)\b"),
            rx(r"\bsuspicious\s+(?:attempt|activity|transaction|payment|login|charge)\b"),
            rx(r"\b(?:fraudulent|unauthori[sz]ed)\s+(?:transaction|payment|activity|charge)\b"),
        ],
    ),
    "transaction": dict(
        label="Transaction detail",
        finding="UNVERIFIED",
        weight=0,
        sources=["stopscams159"],
        reason="Check payments yourself in your banking app or by calling 159. Do not confirm details to the caller.",
        patterns=[rx(r"\b(?:spend|spent|payment|transaction|purchase|charge)\b[^.?!]{0,40}(?:£|\$|€|\bpounds?\b|\bquid\b|\d)")],
    ),
    "safe_advice": dict(
        label="Safe advice",
        finding="CONSISTENT",
        weight=-2,
        sources=["hsbc", "stopscams159"],
        reason="This matches official advice: banks do not ask for codes and you can always call back on a trusted number.",
        patterns=[
            rx(r"\b(?:never|won'?t ever|will not ever|would never|will never)\b[^.?!]{0,30}\b(?:ask|request)\b[^.?!]{0,40}\b(?:pin|passcode|code|password|transfer|move|details)\b"),
            rx(r"\bhang up and (?:call|ring|phone)\b"),
            rx(r"\b(?:number|phone number) on the back of your (?:card|debit card|credit card)\b"),
            rx(r"\b(?:call|ring|dial)\s+159\b"),
            rx(r"\b(?:check|log ?in to|look in|open)\s+(?:your|the)\s+(?:banking )?app\b"),
        ],
    ),
}

ADDRESS = [
    rx(r"\b(?:speaking (?:with|to)|talking (?:with|to)|is that|is this|am i speaking with)\s+(?:mr\.?\s+|mrs\.?\s+|ms\.?\s+|miss\s+)?((?-i:[A-Z][a-z]{2,}))\b"),
    rx(r"^(?:hi|hello|hey|good (?:morning|afternoon|evening)|dear|thanks|thank you)[,!.]?\s+(?:mr\.?\s+|mrs\.?\s+|ms\.?\s+)?((?-i:[A-Z][a-z]{2,}))\b"),
]
NOT_NAMES = {
    "the", "there", "this", "that", "you", "sir", "madam", "everyone", "again", "bank", "team",
    "yes", "okay", "well", "hsbc", "who", "what", "all", "guys", "mate", "love",
}


@cache
def guidance():
    return json.loads(Path("data/guidance.json").read_text())["sources"]


def utterances(transcript):
    """Join Whisper fragments into sentence-sized utterances that keep timestamps."""
    out = []
    for seg in transcript:
        text = seg["text"].strip()
        if not text:
            continue
        last = out[-1] if out else None
        if (
            last
            and not re.search(r"[.?!]$", last["text"])
            and last.get("speaker") == seg.get("speaker")
            and seg["start"] - last["end"] < 1.5
        ):
            last["text"] += " " + text
            last["end"] = seg["end"]
        else:
            out.append(dict(start=seg["start"], end=seg["end"], text=text, speaker=seg.get("speaker")))
    return out


def clauses(text):
    return [c for c in re.split(r"(?<=[.?!])\s+", text) if c.strip()]


def negated(clause, start):
    return bool(NEGATION.search(clause[:start]))


def names(rows):
    found = []
    for u in rows:
        for clause in clauses(u["text"]):
            for pattern in ADDRESS:
                m = pattern.search(clause)
                if m and m[1].casefold() not in NOT_NAMES:
                    found.append((m[1], dict(u, text=clause.strip())))
                    break
    return found


def scan(transcript):
    rows = utterances(transcript)
    hits = []
    for i, u in enumerate(rows):
        recent = " ".join(r["text"] for r in rows[max(0, i - 2) : i + 1])
        for clause in clauses(u["text"]):
            for kind, rule in RULES.items():
                if any(h["kind"] == kind and h["start"] == u["start"] for h in hits):
                    continue
                if rule.get("context") and not rule["context"].search(recent):
                    continue
                for pattern in rule["patterns"]:
                    m = pattern.search(clause)
                    if not m:
                        continue
                    if rule.get("guarded") and negated(clause, m.start()):
                        break
                    hits.append(
                        dict(
                            kind=kind,
                            start=u["start"],
                            end=u["end"],
                            speaker=u.get("speaker"),
                            quote=clause.strip(),
                            match=m[0],
                        )
                    )
                    break
    # A readout request already covered by a direct code request in the same utterance.
    starts = {h["start"] for h in hits if h["kind"] == "code_request"}
    hits = [h for h in hits if not (h["kind"] == "code_readout" and h["start"] in starts)]
    by_speaker = {}
    for name, u in names(rows):
        group = by_speaker.setdefault(u.get("speaker"), [])
        if name.casefold() not in {n.casefold() for n, _ in group}:
            group.append((name, u))
    distinct = next((g for g in by_speaker.values() if len(g) > 1), [])
    if len(distinct) > 1:
        (first, a), (second, b) = distinct[:2]
        hits.append(
            dict(
                kind="name_mismatch",
                start=b["start"],
                end=b["end"],
                speaker=b.get("speaker"),
                quote=f"“{a['text']}” … “{b['text']}”",
                match=f"{first} / {second}",
                names=[first, second],
                first_at=a["start"],
            )
        )
    return hits, rows


FINANCE = rx(
    r"\b(?:bank|card|account|payment|fraud|transfer|funds|pounds?|£|one[- ]?time|pass[- ]?code|otp|via text|text message)\b|" + BANKS
)
GENERIC = rx(r"^(?:code|pin|pin number|password|pass[- ]?word)$")


def describe(hit, bank, finance=True):
    if hit["kind"] == "name_mismatch":
        first, second = hit["names"]
        return dict(
            label="Inconsistent names",
            finding="MISLEADING",
            weight=3,
            sources=[],
            reason=f"The caller addressed you as {first} at {clock(hit['first_at'])} and then as {second}. This may be a script error, a mix-up or a transcription mistake.",
        )
    rule = dict(RULES[hit["kind"]])
    sources = list(rule["sources"])
    word = re.search(CODE, hit.get("match", ""), re.I)
    if hit["kind"] in ("code_request", "code_readout") and not finance and (not word or GENERIC.match(word[0])):
        return dict(
            rule,
            finding="UNVERIFIED",
            weight=1,
            critical=False,
            label="Asks for a code",
            reason="A code was requested without any bank or payment context. Never share codes sent by your bank or a login service.",
        )
    if "hsbc" in sources and bank and bank.casefold() != "hsbc":
        rule["reason"] = rule["reason"].replace("Banks say", "HSBC's published guidance says, and other UK banks give the same advice:")
    elif "hsbc" in sources and bank:
        rule["reason"] = rule["reason"].replace("Banks say", "HSBC says")
    return rule


def clock(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def claimed_bank(text):
    m = re.search(r"\b(" + BANKS + r")\b", text, re.I)
    return m[1].upper() if m and m[1].casefold() in ("hsbc", "tsb", "rbs") else (m[1].title() if m else "")


def directives(level, kinds, bank):
    code = bool(kinds & {"code_request", "code_readout", "warning_dismissal"})
    money = bool(kinds & {"payment_request", "safe_account"})
    items = []
    if code or level == "HIGH":
        items.append(dict(text="Do not read out, type or forward any code you have been sent.", sources=["hsbc"]))
    if money:
        items.append(dict(text="Do not move or send any money.", sources=["hsbc"]))
    if level in ("HIGH", "MEDIUM"):
        items.append(dict(text="Hang up now. You do not need to be polite.", sources=["stopscams159"]))
    if level == "LOW" and not bank and not code:
        return [dict(text="Keep codes private. If a caller asks for money or account details, end the call and verify independently.", sources=["ofcom_action"])]
    call = "Call your bank on 159 or the number on the back of your card. Use another phone if you can, or wait a few minutes first."
    if bank == "HSBC":
        call += " HSBC UK: 03457 404 404 (+44 1226 261 010 from abroad)."
    items.append(dict(text=call, sources=["stopscams159"] + (["hsbc"] if bank == "HSBC" else [])))
    if level != "LOW":
        items.append(
            dict(
                text="If you already gave a code, card details or money, call your bank on 159 immediately so it can stop payments.",
                sources=["ofcom_action", "stopscams159"],
            )
        )
        items.append(
            dict(
                text="Report it to Report Fraud at reportfraud.police.uk or on 0300 123 2040. In Scotland, call Police Scotland on 101.",
                sources=["reportfraud", "takefive"],
            )
        )
        items.append(
            dict(
                text="Text “Call” followed by the caller’s number to 7726 for free.",
                sources=["reportcall", "ofcom_action"],
            )
        )
    return items


def assess(transcript, model_claims=()):
    """Return scam risk, claim rows and directives. model_claims are validated extras."""
    hits, rows = scan(transcript)
    text = " ".join(r["text"] for r in rows)
    bank = claimed_bank(text)
    claims = []
    for hit in hits:
        rule = describe(hit, bank, bool(FINANCE.search(text)))
        claims.append(
            dict(
                start=hit["start"],
                end=hit["end"],
                speaker=hit.get("speaker"),
                quote=hit["quote"],
                kind=hit["kind"],
                label=rule["label"],
                finding=rule["finding"],
                reason=rule["reason"],
                sources=rule["sources"],
                weight=rule["weight"],
                critical=rule.get("critical", False),
                origin="rules",
            )
        )
    # Extra review rows can suggest checks, never raise or lower the risk.
    measured = claims.copy()
    for extra in model_claims:
        if not any(abs(c["start"] - extra["start"]) < 0.01 and c["kind"] == extra["kind"] for c in claims):
            claims.append(extra)
    claims.sort(key=lambda c: (c["start"], -c["weight"]))
    kinds = {c["kind"] for c in measured}
    critical = [c for c in measured if c.get("critical")]
    # Count each signal type once so repeated phrases do not stack.
    weights = {}
    for c in measured:
        if not c.get("critical"):
            weights[c["kind"]] = c["weight"]
    score = sum(w for w in weights.values() if w > 0)
    score += max(-4, sum(w for w in weights.values() if w < 0))
    if critical or score >= 6:
        level = "HIGH"
    elif score >= 3:
        level = "MEDIUM"
    else:
        level = "LOW"
    reasons = sorted({c["label"] for c in measured if c["weight"] > 0}, key=lambda s: s)
    if level == "HIGH":
        action = (
            "Hang up now. Do not read out any code."
            if kinds & {"code_request", "code_readout", "warning_dismissal"}
            else "Hang up now. Do not move money or share details."
        )
    elif level == "MEDIUM":
        action = "Do not act on this call. Hang up and call your bank on 159 or the number on your card."
    else:
        action = (
            "No strong scam pattern was detected. This does not prove who the caller is. If they ask for a code or money, hang up and call 159."
            if rows
            else "No speech was recovered, so the call cannot be assessed."
        )
    steps = directives(level, kinds, bank)
    cited = {key for item in claims + steps for key in item["sources"]}
    return dict(
        level=level,
        action=action,
        score=score,
        signals=reasons,
        bank=bank,
        claims=[{k: v for k, v in c.items() if k != "weight"} for c in claims],
        directives=steps,
        sources={k: guidance()[k] for k in sorted(cited)},
    )


def place_time(result):
    """Best-supported place and time, never from what a caller merely mentions."""
    areas = result.get("areas") or []
    grid = result.get("grid") or {}
    meta = result.get("meta") or {}
    candidates, notes = [], []
    # Ranked: direct measurements first, then experimental methods, then ranked text clues.
    if grid.get("reliable"):
        candidates.append(dict(kind="time", value=grid.get("reason", ""), evidence=["GRID"], basis="GB mains-frequency match"))
    race = result.get("grid_race") or {}
    if race.get("best"):
        result.setdefault("evidence", {})["RACE"] = race["reason"]
        candidates.append(dict(kind="grid region", value=race["best"] + " synchronous grid", evidence=["RACE"], basis="experimental · " + race["reason"]))
    for i, p in enumerate(result.get("doppler") or [], 1):
        if p.get("usable"):
            key = f"DOPPLER{i}"
            result.setdefault("evidence", {})[key] = f"Experimental tone fit · closest at {clock(p['closest_at'])}. Source and listener unknown."
            candidates.append(
                dict(
                    kind="aircraft pass",
                    value=f"Closest approach about {p['closest_m']} m at {clock(p['closest_at'])}, {p['speed_ms']} m/s",
                    evidence=[key],
                    basis="experimental · consistent with a nearby flight path, not a place on its own",
                )
            )
    flick = result.get("flicker") or {}
    if flick.get("usable"):
        notes.append("Video flicker tracked (experimental). It needs a grid comparison before it can date anything.")
    for a in areas[:3]:
        ids = a.get("ids", [])
        if not ({"GPS", "RAIL", "AIR"} & set(ids) or "announcement" in a.get("basis", [])):
            continue
        basis = " · ".join(f"{key} {result.get('evidence',{}).get(key,'')}" for key in ids)
        candidates.append(dict(kind="place", value=a["area"], evidence=ids, basis=basis))
    if meta.get("gps"):
        notes.append("The file has an editable location tag.")
    if meta.get("created"):
        notes.append(f"Editable container date: {meta['created']}.")
    from .places import PLACES

    mentioned = sorted(
        {m[1].title() for seg in result.get("transcript", []) for m in PLACES.finditer(seg["text"])}
    )
    for m in mentioned:
        notes.append(f"“{m}” is mentioned in the call. A place someone mentions does not show where the recording was made.")
    return dict(
        status="Candidates" if candidates else "Not determined",
        candidates=candidates,
        notes=notes,
    )
