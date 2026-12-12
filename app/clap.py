"""Search the audio for a typed sound with CLAP (LAION clap-htsat-unfused, ONNX).

Only window embeddings are kept in memory, keyed by the file hash. The audio is not kept.
Similarities rank windows; they are not calibrated detections.
"""

from collections import OrderedDict
from functools import cache
from pathlib import Path
from threading import Lock

import numpy as np

DIR = Path("models/clap")
RATE = 16000
WINDOW = 5 * RATE
HOP = int(2.5 * RATE)
_store = OrderedDict()
_lock = Lock()


def available():
    return all((DIR / f).exists() for f in ("audio_model.onnx", "text_model_quantized.onnx", "tokenizer.json"))


@cache
def sessions():
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 6
    load = lambda name: ort.InferenceSession(str(DIR / name), options, providers=["CPUExecutionProvider"])  # noqa: E731
    return load("audio_model.onnx"), load("text_model_quantized.onnx")


@cache
def mel_filters():
    from transformers.audio_utils import mel_filter_bank

    return mel_filter_bank(
        num_frequency_bins=513,
        num_mel_filters=64,
        min_frequency=50,
        max_frequency=14000,
        sampling_rate=48000,
        norm="slaney",
        mel_scale="slaney",
    )


def features(clip):
    """ClapFeatureExtractor steps for the unfused model: repeat-pad to 10 s, Slaney mel, dB."""
    from transformers.audio_utils import spectrogram, window_function

    limit = 480000
    if len(clip) < limit:
        clip = np.tile(clip, max(1, limit // max(1, len(clip))))
        clip = np.pad(clip, (0, max(0, limit - len(clip))))
    mel = spectrogram(
        clip[:limit].astype(np.float64),
        window_function(1024, "hann"),
        frame_length=1024,
        hop_length=480,
        power=2.0,
        mel_filters=mel_filters(),
        log_mel="dB",
    )
    return mel.T[None].astype(np.float32)


@cache
def tokenizer():
    from tokenizers import Tokenizer

    return Tokenizer.from_file(str(DIR / "tokenizer.json"))


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def embed_audio(samples, progress=None):
    from scipy.signal import resample_poly

    audio, _ = sessions()
    samples = np.asarray(samples, dtype=np.float32)
    starts = list(range(0, max(1, len(samples) - RATE * 2 + 1), HOP))
    rows = []
    for i in range(0, len(starts), 8):
        if progress:
            progress(i/len(starts))
        clips = [resample_poly(samples[s : s + WINDOW], 3, 1).astype(np.float32) for s in starts[i : i + 8]]
        feats = np.stack([features(c) for c in clips])
        rows.append(audio.run(["audio_embeds"], {"input_features": feats.astype(np.float32)})[0])
    spans = [(s / RATE, min(len(samples), s + WINDOW) / RATE) for s in starts]
    return spans, unit(np.concatenate(rows))


def embed_text(text):
    _, model = sessions()
    ids = tokenizer().encode(text).ids[:77]
    return unit(model.run(["text_embeds"], {"input_ids": np.array([ids], dtype=np.int64)})[0][0])


def index(digest, samples, progress=None):
    if not available():
        return False
    spans, vectors = embed_audio(samples, progress)
    with _lock:
        _store[digest] = (spans, vectors)
        _store.move_to_end(digest)
        while len(_store) > 8:
            _store.popitem(last=False)
    return True


def search(digest, query, limit=8):
    with _lock:
        item = _store.get(digest)
    if item is None:
        return None
    spans, vectors = item
    query = " ".join(query.split())[:120]
    sims = vectors @ embed_text(query)
    # Prompting with "the sound of" is the usual CLAP convention.
    if not query.lower().startswith(("the sound", "a sound", "sound of")):
        sims = np.maximum(sims, vectors @ embed_text("the sound of " + query))
    spread = float(sims.std()) or 1.0
    z = (sims - float(np.median(sims))) / spread
    order = np.argsort(-sims)[:limit]
    return [
        dict(
            start=round(spans[i][0], 2),
            end=round(spans[i][1], 2),
            similarity=round(float(sims[i]), 3),
            stands_out=round(float(z[i]), 2),
            match=strength(float(sims[i])),
        )
        for i in order
    ]


# Provisional cut-offs from four development queries; not calibrated.
def strength(sim):
    return "strong" if sim >= 0.45 else "possible" if sim >= 0.25 else "none"
