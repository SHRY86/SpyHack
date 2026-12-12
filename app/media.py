from .caller import pressure, transcribe
from .aircraft import nearby
from .review import review
from .places import candidates, coordinate, coords, present_places, area
from datetime import datetime, timezone
from .sources import grid_check, weather
import re
from .enf import extract
from .claims import Claims
from .interpret import interpret
from .sounds import tag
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
                "created": (
                    container.metadata.get("creation_time")
                    or stream.metadata.get("creation_time", "")
                )[:80],
                "gps": next(
                    (
                        coordinate(v)
                        for k, v in {**stream.metadata, **container.metadata}.items()
                        if k.lower()
                        in (
                            "location",
                            "location-eng",
                            "com.apple.quicktime.location.iso6709",
                            "gpscoordinates",
                        )
                        and coordinate(v)
                    ),
                    None,
                ),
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


def context(claims, transcript, meta):
    """Pick at most one place and one UTC reference. Never geocode arbitrary text."""
    parts = [claims.notes] + [s["text"] for s in transcript]
    names = {name for text in parts for name, _ in present_places(text)}
    place = claims.where or (next(iter(names)) if len(names) == 1 else "")
    point = coords(place) if place else meta.get("gps")
    times = set()
    for text in parts:
        for match in re.findall(
            r"\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?=Z\b| UTC\b)", text
        ):
            try:
                times.add(datetime.fromisoformat(match).replace(tzinfo=timezone.utc))
            except ValueError:
                pass
    utc = claims.utc
    basis = "entered time"
    if not utc and len(times) == 1:
        utc = next(iter(times))
        basis = "time mentioned in text"
    if not utc and not times and meta.get("created"):
        try:
            stamp = datetime.fromisoformat(meta["created"])
            if stamp.tzinfo:
                utc = stamp.astimezone(timezone.utc)
                basis = "editable creation time"
        except (ValueError, OverflowError):
            pass
    return point, utc, basis


def analyse(raw, claims=Claims(), online=False, ai=False, viewer=False):
    samples, meta = decode(raw)
    events = tag(samples)
    transcript = transcribe(samples, events)
    hum = extract(samples)
    log = {"Whisper": "Ran locally", "YAMNet & PANNs": "Ran locally"}
    evidence = {}
    areas = candidates(meta, transcript, events, evidence)
    point, utc, basis = context(claims, transcript, meta)
    log["Time reference"] = (
        f"{utc.isoformat()} · {basis}" if utc else "No unambiguous UTC time"
    )
    grid = grid_check(hum, utc, online, log)
    if "searched" in grid:
        log["NESO"] += " · Supported by National Energy SO Open Data"
    if "samples" in grid:
        log["Elexon"] += (
            f" · Contains BMRS data © Elexon Limited copyright and database right {utc.year}."
        )
    text = claims.notes + " " + " ".join(t["text"] for t in transcript)
    log["Open-Meteo"] = "Skipped · no weather claim"
    met = None
    if re.search(r"\b(rain|raining|rainy|snow|snowing|dry)\b", text, re.I):
        met = weather(utc, point, online, log)
        if met:
            met["area"] = area(point)
            met["basis"] = basis
    log["Rail HSP"] = "Not queried · subscription and station pair needed"
    log["Bus Open Data"] = "Not queried · route and registered API access needed"
    aircraft = nearby(claims, events)
    log["adsb.lol"] = (
        aircraft[0]
        if aircraft
        else "Skipped · needs strong aircraft tag, place and UTC"
    )
    if aircraft and "unavailable" in aircraft[0]:
        log["adsb.lol"] += (
            f" Import {claims.utc:%Y.%m.%d} traces from the daily archive."
        )

    result = {
        "meta": meta,
        "sources": log,
        "evidence": evidence,
        "areas": areas,
        "weather": met,
        "transcript": transcript,
        "warnings": pressure(
            claims.notes + " " + " ".join(t["text"] for t in transcript)
        ),
        "review": review(samples, meta, claims) + aircraft,
        "claims": claims.model_dump(),
        "events": events,
        "enf": hum,
        "grid": grid,
        **charts(samples),
    }

    if viewer:
        from .audio_view import pack

        result["viewer"] = pack(samples)
    result["verdicts"] = interpret(result, claims, ai)
    return result


def charts(samples):
    peaks = [round(float(np.max(np.abs(c))), 3) for c in np.array_split(samples, 400)]
    idx = np.linspace(0, len(samples) - 256, 400, dtype=int)
    frames = samples[idx[:, None] + np.arange(256)] * np.hanning(256)
    power = np.abs(np.fft.rfft(frames, axis=1)[:, :128])
    spectrum = np.clip(255 + 65 * np.log10(power / 64 + 1e-6), 0, 255)
    return {"wave": peaks, "spectrum": spectrum.astype(np.uint8).tolist()}
