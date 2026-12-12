import numpy as np
import re
from functools import cache
from faster_whisper import WhisperModel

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


@cache
def decoder():
    return WhisperModel(
        "models/whisper",
        device="cpu",
        compute_type="int8",
        cpu_threads=4,
        local_files_only=True,
    )


def transcribe(samples, events=None):
    if not np.any(samples):
        return []
    # Speech activity is independent of sound tagging and runs locally.
    parts, _ = decoder().transcribe(
        samples,
        language="en",
        beam_size=2,
        condition_on_previous_text=False,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 400},
    )
    return [
        {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        for s in parts
        if s.text.strip() and s.no_speech_prob < 0.65 and s.avg_logprob > -1
    ]
