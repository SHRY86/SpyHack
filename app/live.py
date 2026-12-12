import hashlib
import numpy as np
from .sounds import tag


class Monitor:
    def __init__(self):
        self.audio = np.empty(0, np.float32)
        self.digest = hashlib.sha256()
        self.elapsed = 0

    def process(self, packet):
        self.digest.update(packet)
        self.elapsed += 1
        x = np.frombuffer(packet, "<i2").astype(np.float32) / 32768
        self.audio = np.concatenate((self.audio, x))[-64000:]
        events = tag(self.audio)
        offset = self.elapsed - len(self.audio) / 16000
        for event in events:
            event["start"] = round(event["start"] + offset, 2)
            event["end"] = round(event["end"] + offset, 2)
        warning = ""
        if np.max(np.abs(x)) < 0.005:
            warning = "Very quiet. Move closer or check the source."
        if np.mean(np.abs(x) > 0.998) > 0.01:
            warning = "Clipping. Reduce the volume."
        return {
            "events": events,
            "seconds": self.elapsed,
            "sha256": self.digest.hexdigest(),
            "wave": [float(np.abs(a).max()) for a in np.split(x, 400)],
            "warning": warning,
        }
