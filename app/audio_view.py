"""Complete 16 kHz analysis track and listening-only harmonic/percussive masks."""

import base64
import io
import wave
import numpy as np
from scipy import signal, ndimage


def wav(x):
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", ""))
        f.writeframes(np.clip(x * 32768, -32768, 32767).astype("<i2").tobytes())
    return out.getvalue()


def pack(x):
    padded = np.pad(x, (256, 256))
    frames = np.lib.stride_tricks.sliding_window_view(padded, 512)[::256]
    spectrum = np.empty((len(frames), 256), np.uint8)
    window = np.hanning(512)
    for i in range(0, len(frames), 512):
        values = abs(np.fft.rfft(frames[i : i + 512] * window, axis=1)[:, :256]) / 128
        spectrum[i : i + 512] = np.clip(255 + 55 * np.log10(values + 1e-7), 0, 255)
    return dict(
        audio=base64.b64encode(wav(x)).decode(),
        bins=base64.b64encode(spectrum).decode(),
    )


def listen(x, mode):
    _, _, s = signal.stft(x, fs=16000, nperseg=512, noverlap=384)
    p = abs(s) ** 2
    horizontal = ndimage.median_filter(p, size=(1, 17))
    vertical = ndimage.median_filter(p, size=(17, 1))
    mask = (horizontal if mode == "tonal" else vertical) / (
        horizontal + vertical + 1e-12
    )
    _, out = signal.istft(s * mask, fs=16000, nperseg=512, noverlap=384)
    return wav(out[: len(x)])
