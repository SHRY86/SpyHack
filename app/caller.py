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


def model_name():
    from pathlib import Path

    return "small.en" if Path("models/whisper-small/model.bin").exists() else "tiny.en"


@cache
def decoder(size=None):
    size = size or model_name()
    return WhisperModel(
        "models/whisper-small" if size == "small.en" else "models/whisper",
        device="cpu",
        compute_type="int8",
        cpu_threads=6,
        local_files_only=True,
    )


def transcribe_full(samples, progress=None, diarize=True):
    """Whole-file transcript with word timing, split into speaker turns."""
    from .speakers import assign, diarize as separate

    samples = np.asarray(samples, dtype=np.float32)
    if not np.any(samples):
        return [], []
    parts, info = decoder().transcribe(
        samples,
        language="en",
        beam_size=5,
        word_timestamps=True,
        condition_on_previous_text=False,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 400},
    )
    words = []
    total = max(1.0, len(samples) / 16000)
    for s in parts:
        if progress:
            progress(min(1.0, s.end / total))
        if not s.text.strip() or s.no_speech_prob > 0.65 or s.avg_logprob < -1:
            continue
        words.extend(dict(start=w.start, end=w.end, word=w.word) for w in s.words or [])
    turns = separate(samples) if words and diarize else []
    return assign(words, turns), turns


def transcribe(samples, events=None):
    if not np.any(samples):
        return []
    # Speech activity is independent of sound tagging and runs locally.
    parts, _ = decoder("tiny.en").transcribe(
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
