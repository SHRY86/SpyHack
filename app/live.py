import hashlib
import numpy as np
from pocketsphinx import Decoder
from .caller import pressure, transcribe
from .claims import Claims, verdicts
from .sounds import tag


class Monitor:
    def __init__(self):
        self.audio = np.empty(0, np.float32)
        self.digest = hashlib.sha256()
        self.decoder = None
        self.elapsed = 0
        self.claims = Claims()
        self.best = {}

    def process(self, packet):
        self.digest.update(packet)
        self.elapsed += 1
        x = np.frombuffer(packet, "<i2").astype(np.float32) / 32768
        self.audio = np.concatenate((self.audio, x))[-64000:]
        events = tag(self.audio)
        if (
            self.elapsed % 4 == 0
            and self.decoder is None
            and any(e["label"] == "Speech" for e in events)
        ):
            self.decoder = Decoder(loglevel="ERROR")
        transcript = (
            transcribe(self.audio, events, self.decoder)
            if self.elapsed % 4 == 0
            else []
        )
        offset = self.elapsed - len(self.audio) / 16000
        for event in events:
            event["start"] = round(event["start"] + offset, 2)
            event["end"] = round(event["end"] + offset, 2)
        for seg in transcript:
            seg["start"] += offset
        warning = ""
        if np.max(np.abs(x)) < 0.005:
            warning = "Very quiet. Move closer or check the source."
        if np.mean(np.abs(x) > 0.998) > 0.01:
            warning = "Clipping. Reduce the volume."
        for e in events:
            if e["score"] > self.best.get(e["label"], {}).get("score", 0):
                self.best[e["label"]] = e
        return {
            "verdicts": verdicts(self.claims, self.best.values()),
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
