import re
from pocketsphinx import Decoder

PATTERNS = {
    "Urgency": r"urgent(?:ly)?|right now|immediately|act now|within \d+ minutes|hurry|straight away",
    "Secrecy": r"keep (?:this |it )?(?:a )?secret|don['’]?t tell|do not tell|between us|tell no one|stay on the line",
    "Payment": r"gift cards?|wire (?:me |the )?(?:money|funds)|transfer|send (?:me )?(?:cash|money)|pay (?:me|now)|bitcoin|safe account",
    "Code request": r"verification code|one[- ]time (?:code|pass(?:word|code))|passcode|security code|otp|pin number|(?:read|send|tell|give|share) .{0,20}code",
}


def pressure(text):
    return [
        key
        for key, rule in PATTERNS.items()
        if re.search(r"\b(?:" + rule + r")\b", text, re.I)
    ]


def transcribe(samples, events):
    # Bound the work and avoid inventing speech over noise-only clips.
    segments = []
    decoder = None
    for start in range(0, len(samples) // 16000 + 1, 8):
        if not any(
            e["label"] == "Speech" and e["end"] > start and e["start"] < start + 8
            for e in events
        ):
            continue
        if decoder is None:
            decoder = Decoder(loglevel="ERROR")
        chunk = samples[start * 16000 : (start + 8) * 16000]
        if not len(chunk):
            continue
        decoder.start_utt()
        decoder.process_raw((chunk * 32767).astype("<i2").tobytes(), False, True)
        decoder.end_utt()
        if decoder.hyp() and decoder.hyp().hypstr:
            segments.append({"start": start, "text": decoder.hyp().hypstr})
    return segments
