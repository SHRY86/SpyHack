from .caller import pressure, transcribe_full, model_name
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
from tempfile import TemporaryFile
import hashlib
import av
import numpy as np

RATE = 16000
MAX_SIZE = 1024**3
MAX_SECONDS = 3600
FORMATS = "wav,mp3,flac,ogg,aac,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,asf,aiff,amr"


def decode(raw, progress=None):
    stream_input = raw if hasattr(raw, "read") else io.BytesIO(raw)
    digest = hashlib.sha256()
    stream_input.seek(0)
    while block := stream_input.read(1024 * 1024):
        digest.update(block)
    size = stream_input.tell()
    stream_input.seek(0)
    try:
        with (
            TemporaryFile() as decoded,
            av.open(
                stream_input,
                options={"format_whitelist": FORMATS, "protocol_whitelist": "none"},
            ) as container,
        ):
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
                "bytes": size,
                "sha256": digest.hexdigest(),
            }
            convert = av.AudioResampler(format="s16", layout="mono", rate=RATE)
            estimate = (container.duration or 0) / 1e6
            count = 0

            def append(frame):
                nonlocal count
                for out in convert.resample(frame):
                    count += out.samples
                    if count > RATE * MAX_SECONDS:
                        raise ValueError("Choose up to 60 minutes of audio.")
                    decoded.write(
                        (out.to_ndarray().ravel().astype(np.float32) / 32768).tobytes()
                    )
                    if progress and count % (RATE * 5) < out.samples:
                        progress(
                            min(9, 9 * count / RATE / max(1, estimate)), "Decoding"
                        )

            for frame in container.decode(stream):
                append(frame)
            append(None)
            decoded.flush()
            if count:
                samples = np.memmap(decoded, dtype="float32", mode="r", shape=(count,))
    except (av.error.FFmpegError, EOFError, OverflowError) as exc:
        raise ValueError(
            "Cannot read this recording. Try WAV, MP3, MP4 or WebM."
        ) from exc
    if count < RATE // 4:
        raise ValueError("Choose at least a quarter second of audio.")
    meta["seconds"] = count / RATE
    return samples, meta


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


def analyse(
    raw, claims=Claims(), online=False, ai=False, viewer=False, progress=None, local_ai=True, offline=False
):
    if offline:
        online = ai = False
    update = progress or (lambda *_: None)
    samples, meta = decode(raw, update)
    events = []
    for start in range(0, len(samples), 48 * RATE):
        block = np.asarray(samples[start : start + 48 * RATE])
        update(10 + 40 * start / len(samples), "Comparing sound models")
        tagged = tag(block)
        for row in tagged:
            for k in ("start", "end"):
                row[k] = round(row[k] + start / RATE, 3)
        events.extend(tagged)
    from .sounds import catalogue
    from . import clap

    sound_labels = catalogue(events)
    searchable = False
    if clap.available() and len(samples) <= 1800 * RATE:
        update(49, "Indexing sounds for search")
        searchable = clap.index(meta["sha256"], samples)
    update(50, "Transcribing and separating speakers locally")
    transcript, turns = transcribe_full(
        samples, lambda f: update(50 + 34 * f, "Transcribing locally")
    )
    update(86, "Measuring mains hum")
    # Date the opening only. Do not assume a long recording is continuous.
    hum = extract(samples[: 600 * RATE])
    trace = list(hum["trace"])
    for start in range(597 * RATE, len(samples) - 3 * RATE, 597 * RATE):
        update(87, "Measuring later hum")
        more = extract(samples[start : start + 600 * RATE])
        trace.extend(
            more["trace"]
            if more.get("harmonic") == hum.get("harmonic")
            else [None] * len(more["trace"])
        )
    from .speakers import available as diarizer

    log = {
        "Whisper": f"Ran locally · {model_name()}",
        "Speaker separation": (
            f"Ran locally · {len({t[2] for t in turns})} speaker(s)"
            if turns
            else ("Ran locally · no turns found" if diarizer() else "Model not installed")
        ),
        "YAMNet & PANNs": "Ran locally · fused labels with confidence tiers",
        "CLAP search": "Ran locally · window embeddings kept in memory only" if searchable else "Not indexed",
    }
    evidence = {}
    areas = candidates(meta, transcript, events, evidence)
    point, utc, basis = context(claims, transcript, meta)
    log["Time reference"] = (
        f"{utc.isoformat()} · {basis}" if utc else "No unambiguous UTC time"
    )
    grid = grid_check(hum, utc, online, log)
    if len(samples) > 600 * RATE:
        grid["reason"] += " Dating and quality use the first ten minutes only."
        hum["trace"] = trace
    update(90, "Checking evidence")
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
        "sound_labels": sound_labels,
        "sound_search": searchable,
        "enf": hum,
        "grid": grid,
        **charts(samples),
    }

    update(92, "Preparing report")
    if viewer and len(samples) <= 600 * RATE:
        from .audio_view import pack

        result["viewer"] = pack(samples)
    from .credentials import inspect
    from .fusion import fuse

    inspect(raw, meta["container"], log, evidence)
    result["verdicts"] = interpret(result, claims, ai)
    update(93, "Comparing location and time")
    fuse(result, claims, point, utc, online)
    from .scam import assess, place_time

    update(93, "Asking the local AI to review claims")
    from .llm import review as ai_review
    from .scam import claimed_bank

    extra, summary = [], ""
    if local_ai:
        extra, summary, log["Local AI"] = ai_review(
            transcript, claimed_bank(" ".join(t["text"] for t in transcript))
        )
    else:
        log["Local AI"] = "Off · rules only"
    log["Network"] = (
        "Strict offline · no internet requests" if offline else ("Public lookups on" if online else "No internet lookups")
    )
    from . import doppler, flicker, gridrace

    update(93.2, "Experimental location and time checks")
    result["doppler"] = doppler.passes(samples, events)
    log["Aircraft Doppler"] = (
        f"Ran locally · {len(result['doppler'])} aircraft stretch(es) · experimental"
        if result["doppler"]
        else "Skipped · no aircraft sound of 8 s or more"
    )
    result["grid_race"] = gridrace.run(hum, utc, basis, online, log)
    result["flicker"] = None
    if meta.get("video"):
        try:
            result["flicker"] = flicker.track(*flicker.luma_means(raw))
            log["Video flicker"] = "Ran locally · experimental · " + result["flicker"]["reason"]
        except (av.error.FFmpegError, ValueError) as exc:
            log["Video flicker"] = f"Could not read frames ({type(exc).__name__})"
    result["scam"] = assess(transcript, extra)
    result["scam"]["summary"] = summary
    result["place_time"] = place_time(result)
    from .voice import analyse as voice_check, available as voice_ready

    update(93.5, "Scoring voices for synthetic speech")
    result["voice"] = voice_check(samples, turns, transcript, lambda f: update(93.5 + 0.4 * f, "Scoring voices locally"))
    log["Synthetic voice"] = (
        f"Ran locally · Pellav2 · {len(result['voice']['timeline'])} windows"
        if voice_ready()
        else "Model not installed"
    )
    if progress:
        progress(94, "Preparing audio explorer", samples)
    return result


def charts(samples):
    peaks = [round(float(np.max(np.abs(c))), 3) for c in np.array_split(samples, 400)]
    idx = np.linspace(0, len(samples) - 256, 400, dtype=int)
    frames = samples[idx[:, None] + np.arange(256)] * np.hanning(256)
    power = np.abs(np.fft.rfft(frames, axis=1)[:, :128])
    spectrum = np.clip(255 + 65 * np.log10(power / 64 + 1e-6), 0, 255)
    return {"wave": peaks, "spectrum": spectrum.astype(np.uint8).tolist()}
