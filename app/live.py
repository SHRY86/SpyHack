"""Live capture. A fast path labels sounds every second; a slow path transcribes
pause-delimited utterances, raises scam alerts and scores the voice in the background."""

import hashlib
import time

import numpy as np

from .caller import pressure
from .claims import Claims
from .interpret import interpret
from .places import candidates
from .sounds import tag

RATE = 16000
SPEECH_RMS = 0.006  # about -44 dBFS
MAX_UTTERANCE = 6
ALERT_KINDS = {"code_request", "code_readout", "payment_request", "safe_account", "secrecy", "warning_dismissal", "remote_access"}


class Monitor:
    def __init__(self):
        self.audio = np.empty(0, np.float32)
        self.digest = hashlib.sha256()
        self.elapsed = 0
        self.claims = Claims()
        self.best = {}
        self.recent = set()
        self.transcript = []
        self.pending = []
        self.pending_start = None
        self.alerted = set()

    def utterance(self, x):
        """Collect speech; return (samples, start) when a pause or the length cap ends it."""
        frames = x[: len(x) // 1600 * 1600].reshape(-1, 1600)
        loud = np.sqrt((frames**2).mean(1)) > SPEECH_RMS
        if loud.any() or self.pending:
            if not self.pending:
                self.pending_start = self.elapsed - 1
            self.pending.append(x)
        if not self.pending:
            return None
        length = len(self.pending)
        paused = not loud[-6:].any()
        if (paused and length >= 2) or length >= MAX_UTTERANCE:
            samples = np.concatenate(self.pending)
            start = self.pending_start
            self.pending, self.pending_start = [], None
            if np.sqrt(np.mean(samples**2)) > SPEECH_RMS / 2:
                return samples, start
        return None

    def process(self, packet):
        """Fast path. Returns (tick, utterance or None)."""
        self.digest.update(packet)
        self.elapsed += 1
        x = np.frombuffer(packet, "<i2").astype(np.float32) / 32768
        self.audio = np.concatenate((self.audio, x))[-2 * RATE :]
        events = tag(self.audio)
        offset = self.elapsed - len(self.audio) / RATE
        for event in events:
            event["start"] = round(event["start"] + offset, 2)
            event["end"] = round(event["end"] + offset, 2)
        warning = ""
        if np.max(np.abs(x)) < 0.005:
            warning = "Very quiet. Move closer or check the source."
        if np.mean(np.abs(x) > 0.998) > 0.01:
            warning = "Clipping. Reduce the volume."
        for e in events:
            if e["score"] > self.best.get(e["label"], {}).get("score", 0):
                self.best[e["label"]] = e
        result = dict(
            events=list(self.best.values()),
            meta={},
            sources={"Whisper": "Local · pause-delimited utterances", "Public data": "Off in live mode"},
            evidence={},
            transcript=self.transcript,
        )
        result["areas"] = candidates({}, self.transcript, result["events"], result["evidence"])
        result["verdicts"] = interpret(result, self.claims)
        # Require persistence across consecutive ticks. Quiet frames reset the display.
        active = (
            {e["label"] for e in events if e["label"] not in ("Silence", "Unknown sound")}
            if np.mean(x * x) >= 1e-6
            else set()
        )
        display = sorted(self.recent & active)
        self.recent = active
        tick = {
            **result,
            "type": "tick",
            "display": display,
            "events": events,
            "seconds": self.elapsed,
            "sha256": self.digest.hexdigest(),
            "wave": [float(np.abs(a).max()) for a in np.split(x, 400)],
            "warning": warning,
            "transcript": [],
            "warnings": pressure(self.claims.notes),
        }
        ready = self.utterance(x)
        if ready is None and len(self.pending) >= 2 and len(self.pending) % 2 == 0:
            # Partial transcript of the growing utterance so alerts do not wait for a pause.
            ready = (np.concatenate(self.pending), self.pending_start, True)
        return tick, ready

    def known(self, kind, start):
        return any(k == kind and abs(t - start) < 2.5 for k, t in self.alerted)

    def slow(self, samples, start, received, partial=False):
        """Resolve urgent speech before scheduling any voice check."""
        from .caller import transcribe_full
        from .scam import assess

        segments, _ = transcribe_full(samples, diarize=False)
        for s in segments:
            s["start"] = round(s["start"] + start, 2)
            s["end"] = round(s["end"] + start, 2)
            s["speaker"] = "Live"
        if not partial:
            self.transcript.extend(segments)
            self.transcript = self.transcript[-400:]
        scam = assess(self.transcript + (segments if partial else []))
        alerts = []
        for c in scam["claims"]:
            if c["kind"] in ALERT_KINDS and c["start"] >= start - 0.5 and not self.known(c["kind"], c["start"]):
                self.alerted.add((c["kind"], c["start"]))
                alerts.append(c)
        windows = []
        if partial:
            return {
                "type": "partial",
                "alerts": alerts,
                "risk": {k: scam[k] for k in ("level", "action", "signals")},
                "delay": round(time.monotonic() - received, 2),
            }
        return {
            "type": "speech",
            "start": start,
            "end": round(start + len(samples) / RATE, 2),
            "transcript": segments,
            "alerts": alerts,
            "risk": {k: scam[k] for k in ("level", "action", "signals")},
            "directives": scam["directives"],
            "voice": windows,
            "warnings": pressure(" ".join(s["text"] for s in segments)),
            "delay": round(time.monotonic() - received, 2),
        }

    @staticmethod
    def score(samples, start, received, transcript):
        from . import voice

        relative = [dict(s, start=s["start"]-start, end=s["end"]-start) for s in transcript]
        windows = voice.analyse(samples, transcript=relative)["timeline"]
        for w in windows:
            w["start"] += start
            w["end"] += start
        return dict(type="voice", voice=windows, delay=round(time.monotonic()-received, 2))
