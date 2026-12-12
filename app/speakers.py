"""Local speaker separation (pyannote segmentation 3.0 + WeSpeaker embeddings via sherpa-onnx)."""

from functools import cache
from pathlib import Path

import numpy as np

SEGMENT = Path("models/diar/sherpa-onnx-pyannote-segmentation-3-0/model.onnx")
EMBED = Path("models/diar/wespeaker_en_voxceleb_resnet34_LM.onnx")


def available():
    return SEGMENT.exists() and EMBED.exists()


@cache
def engine():
    import sherpa_onnx

    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(SEGMENT)),
            num_threads=4,
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(EMBED), num_threads=4),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=-1, threshold=0.5),
        min_duration_on=0.3,
        min_duration_off=0.5,
    )
    if not config.validate():
        raise RuntimeError("Invalid diarization config")
    return sherpa_onnx.OfflineSpeakerDiarization(config)


def diarize(samples):
    """Return [(start, end, 'Speaker N')] numbered by first appearance."""
    if not available() or len(samples) < 16000:
        return []
    result = engine().process(np.ascontiguousarray(samples, dtype=np.float32)).sort_by_start_time()
    names, turns = {}, []
    for seg in result:
        names.setdefault(seg.speaker, f"Speaker {len(names) + 1}")
        turns.append((float(seg.start), float(seg.end), names[seg.speaker]))
    return turns


def label(start, end, turns):
    best, overlap = None, 0.0
    for a, b, who in turns:
        o = min(b, end) - max(a, start)
        if o > overlap:
            best, overlap = who, o
    if best is None and turns:
        mid = (start + end) / 2
        best = min(turns, key=lambda t: min(abs(t[0] - mid), abs(t[1] - mid)))[2]
    return best


def assign(words, turns):
    """Group words into sentences, give each sentence its majority speaker, then merge
    consecutive sentences from the same speaker. words: [{start,end,word}]"""
    sentences, current = [], []
    for i, w in enumerate(words):
        current.append(w)
        gap = words[i + 1]["start"] - w["end"] if i + 1 < len(words) else 9
        if w["word"].rstrip().endswith((".", "?", "!")) or gap > 1.2:
            sentences.append(current)
            current = []
    if current:
        sentences.append(current)
    out = []
    for group in sentences:
        votes = {}
        for w in group:
            who = label(w["start"], w["end"], turns) if turns else None
            votes[who] = votes.get(who, 0) + (w["end"] - w["start"])
        who = max(votes, key=votes.get)
        text = "".join(w["word"] for w in group).strip()
        start, end = group[0]["start"], group[-1]["end"]
        last = out[-1] if out else None
        if last and last["speaker"] == who and start - last["end"] < 1.2 and end - last["start"] < 8:
            last["text"] += " " + text
            last["end"] = end
        else:
            out.append(dict(start=start, end=end, text=text, speaker=who))
    for seg in out:
        seg["start"] = round(float(seg["start"]), 2)
        seg["end"] = round(float(seg["end"]), 2)
    return [s for s in out if s["text"]]
