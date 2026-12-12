import io
import hashlib
import av
import numpy as np

RATE = 16000
MAX_SIZE = 64 * 1024**2
MAX_SECONDS = 600
FORMATS = "wav,mp3,flac,ogg,aac,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,asf,aiff,amr"


def decode(raw):
    try:
        with av.open(
            io.BytesIO(raw),
            options={"format_whitelist": FORMATS, "protocol_whitelist": "none"},
        ) as container:
            if not container.streams.audio:
                raise ValueError("No audio track found.")
            stream = container.streams.audio[0]
            meta = {
                "container": container.format.name,
                "codec": stream.codec_context.name,
                "sample_rate": stream.rate,
                "channels": stream.channels,
                "created": container.metadata.get("creation_time", "")[:80],
                "video": bool(container.streams.video),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
            convert = av.AudioResampler(format="s16", layout="mono", rate=RATE)
            chunks = []
            count = 0

            def append(frame):
                nonlocal count
                for out in convert.resample(frame):
                    count += out.samples
                    if count > RATE * MAX_SECONDS:
                        raise ValueError("Choose up to 10 minutes of audio.")
                    chunks.append(out.to_ndarray().ravel())

            for frame in container.decode(stream):
                append(frame)
            append(None)
    except (av.error.FFmpegError, EOFError, OverflowError) as exc:
        raise ValueError(
            "Cannot read this recording. Try WAV, MP3, MP4 or WebM."
        ) from exc
    if count < RATE // 4:
        raise ValueError("Choose at least a quarter second of audio.")
    meta["seconds"] = count / RATE
    return np.concatenate(chunks).astype(np.float32) / 32768, meta


def analyse(raw):
    samples, meta = decode(raw)
    return {"meta": meta}
