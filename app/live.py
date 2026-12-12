import hashlib
import numpy as np
from .caller import pressure, transcribe
from .claims import Claims
from .interpret import interpret
from .places import candidates
from .sounds import tag


class Monitor:
    def __init__(self):
        self.audio = np.empty(0, np.float32)
        self.digest = hashlib.sha256()
        self.elapsed = 0
        self.claims = Claims()
        self.best = {}
        self.recent = set()
        self.transcript = []

    def process(self, packet):
        self.digest.update(packet)
        self.elapsed += 1
        x = np.frombuffer(packet, "<i2").astype(np.float32) / 32768
        self.audio = np.concatenate((self.audio, x))[-64000:]
        events = tag(self.audio)
        transcript = transcribe(self.audio, events) if self.elapsed % 4 == 0 else []
        offset = self.elapsed - len(self.audio) / 16000
        for event in events:
            event["start"] = round(event["start"] + offset, 2)
            event["end"] = round(event["end"] + offset, 2)
        for seg in transcript:
            seg["start"] += offset
            seg["end"] += offset
        warning = ""
        if np.max(np.abs(x)) < 0.005:
            warning = "Very quiet. Move closer or check the source."
        if np.mean(np.abs(x) > 0.998) > 0.01:
            warning = "Clipping. Reduce the volume."
        for e in events:
            if e["score"] > self.best.get(e["label"], {}).get("score", 0):
                self.best[e["label"]] = e
        self.transcript.extend(transcript)
        self.transcript = self.transcript[-100:]
        result = dict(
            events=list(self.best.values()),
            meta={},
            sources={
                "Whisper": "Local · four-second blocks",
                "Public data": "Off in live mode",
            },
            evidence={},
            transcript=self.transcript,
        )
        result["areas"] = candidates(
            {}, self.transcript, result["events"], result["evidence"]
        )
        result["verdicts"] = interpret(result, self.claims)
        # Require persistence across overlapping windows. Quiet frames reset the display.
        active = (
            {
                e["label"]
                for e in events
                if e["end"] > self.elapsed - 1 and e["label"] != "Silence"
            }
            if np.mean(x * x) >= 1e-6
            else set()
        )
        display = sorted(self.recent & active)
        self.recent = active
        return {
            **result,
            "display": display,
            "events": events,
            "seconds": self.elapsed,
            "sha256": self.digest.hexdigest(),
            "wave": [float(np.abs(a).max()) for a in np.split(x, 400)],
            "warning": warning,
            "transcript": transcript,
            "warnings": pressure(
                self.claims.notes + " " + " ".join(t["text"] for t in transcript)
            ),
        }
