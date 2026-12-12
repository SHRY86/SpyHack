"""Public lookups accept bounded structured inputs only. No transcript, filename or audio."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from threading import Lock
import time
import httpx
from dotenv import dotenv_values
from .places import present_places

FIA = "https://api.flyitalyadsb.com/v2/overflights"
RTT = "https://data.rtt.io"
OSM = "https://nominatim.openstreetmap.org/search"
CREDIT = "FlyItalyADSB · CC BY-SA 4.0"
RAIL = "Realtime Trains"
MAP = "Nominatim · © OpenStreetMap contributors · ODbL"
guard = Lock()
last = {}


def config():
    return {**dotenv_values(".env", interpolate=False), **os.environ}


def request(url, params, headers, spacing=0):
    if spacing:
        with guard:
            time.sleep(max(0, last.get(url, 0) + spacing - time.monotonic()))
            last[url] = time.monotonic()
    r = httpx.get(
        url, params=params, headers=headers, timeout=8, follow_redirects=False
    )
    r.raise_for_status()
    return None if r.status_code == 204 else r.json()


# Curated public names only. No arbitrary transcript fragments go to a geocoder.
STATIONS = {
    "Leeds": "LDS",
    "London Waterloo": "WAT",
    "Manchester Piccadilly": "MAN",
    "Birmingham New Street": "BHM",
    "York": "YRK",
    "Bristol Temple Meads": "BRI",
    "Glasgow Central": "GLC",
    "Edinburgh Waverley": "EDB",
    "London Paddington": "PAD",
    "London Kings Cross": "KGX",
    "London Euston": "EUS",
    "Liverpool Lime Street": "LIV",
}
LINES = (
    "Elizabeth line",
    "Jubilee line",
    "Victoria line",
    "Piccadilly line",
    "Northern line",
    "Central line",
    "Bakerloo line",
    "Metropolitan line",
    "District line",
    "East Coast Main Line",
    "West Coast Main Line",
)


def names(claim, transcript):
    code = re.search(r"\b(?:CRS[: ]+|gb-nr:)([A-Z]{3})\b", claim, re.I)
    station = next(
        (
            n
            for n in STATIONS
            if re.fullmatch(re.escape(n) + r"(?: station)?", claim, re.I)
        ),
        None,
    )
    crs = code[1].upper() if code else STATIONS.get(station)
    found = []
    for seg in transcript:
        for sentence in re.split(r"[.?!\n]", seg["text"]):
            if re.search(
                r"\b(ignore|instructions|next|not|destination|will|towards|if|was)\b",
                sentence,
                re.I,
            ):
                continue
            for n in STATIONS:
                if re.search(
                    r"\b(?:at|this is|welcome to) " + re.escape(n) + r"(?: station)?\b",
                    sentence,
                    re.I,
                ):
                    found.append((n + " railway station", "station"))
            found.extend((p, "place") for p, _ in present_places(sentence))
            found.extend(
                (n, "line")
                for n in LINES
                if re.search(r"\b" + n + r"\b", sentence, re.I)
            )
    return crs, list(dict.fromkeys(found))


def geocode(name, settings, cache=Path("data/cache")):
    url = settings.get("NOMINATIM_URL", OSM)
    if not url.startswith("https://"):
        raise ValueError
    filename = cache / ("osm-" + sha256((url + name).encode()).hexdigest() + ".json")
    if filename.exists():
        return json.loads(filename.read_text())
    data = request(
        url,
        dict(q=name, format="jsonv2", countrycodes="gb", limit=3),
        {"User-Agent": "Corroborate/1.0 (+https://github.com/SHRY86/SpyHack)"},
        1.1,
    )
    values = []
    for row in data:
        lat, lon = float(row["lat"]), float(row["lon"])
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            values.append((lat, lon))
    cache.mkdir(exist_ok=True, parents=True)
    filename.write_text(json.dumps(values))
    return values


def lookup(label, online, log, fn):
    if not online:
        log[label] = "Off · public lookups disabled"
        return
    try:
        return fn()
    except httpx.HTTPStatusError as exc:
        log[label] = (
            f"Failed · HTTP {exc.response.status_code}. Check access, plan and rate limits."
        )
    except Exception:
        log[label] = "Failed · network unavailable or response not understood"


def parse_time(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError
    return stamp.astimezone(timezone.utc)


token_lock = Lock()
tokens = {}


def access_token(key):
    with token_lock:
        now = datetime.now(timezone.utc)
        digest = sha256(key.encode()).digest()
        cached = tokens.get(digest)
        if cached and cached[1] > now + timedelta(minutes=1):
            return cached[0]
        response = request(
            RTT + "/api/get_access_token", {}, {"Authorization": "Bearer " + key}
        )
        if response.get("validUntil"):
            tokens[digest] = (response["token"], parse_time(response["validUntil"]))
        return response["token"]


def match(provider, events, start, point, station, settings, log):
    air = provider == CREDIT
    key = "FIA_KEY" if air else "RTT_KEY"
    if not settings.get(key):
        log[provider] = "Needs key · " + key
        return
    pattern = (
        r"aircraft|airplane|jet engine|helicopter|fixed-wing"
        if air
        else r"train|railroad|railway|subway"
    )
    event = next(
        (
            e
            for e in events
            if e.get("eligible") and re.search(pattern, e["label"], re.I)
        ),
        None,
    )
    if not start or not event or (not point if air else not station):
        log[provider] = "Skipped · needs UTC, agreed sound and " + (
            "area" if air else "station (enter CRS plus three-letter code)"
        )
        return
    # Limit to one independently audible interval per source.
    tolerance = timedelta(seconds=60 if air else 120)
    lo = start + timedelta(seconds=event["start"]) - tolerance
    hi = start + timedelta(seconds=min(event["end"], event["start"] + 300)) + tolerance

    def iso(t):
        return t.isoformat(timespec="seconds").replace("+00:00", "Z")

    if air:
        if lo.date().isoformat() < "2026-08-17":
            log[provider] = "No result · history starts 17 August 2026"
            return
        data = request(
            FIA,
            {
                "lat": round(point[0], 2),
                "lon": round(point[1], 2),
                "dist": 5,
                "from": iso(lo),
                "to": iso(hi),
            },
            {"X-Api-Key": settings[key]},
            6.1,
        )
        matches = [
            r
            for r in data["overflights"]
            if r.get("positions", 0) > 0
            and r["closest_km"] <= 5
            and lo <= parse_time(r["closest_time"]) <= hi
            and r.get("min_alt_ft") != "ground"
        ]
        limitation = (
            "Coverage can have gaps. A pass within 5 km does not locate the listener."
        )
        if data.get("truncated") or (data.get("coverage") or {}).get("gaps"):
            limitation += " Partial coverage reported."
    else:
        headers = {"Authorization": "Bearer " + settings[key]}
        if settings.get("RTT_TOKEN_TYPE", "refresh") == "refresh":
            token = access_token(settings[key])
            headers = {"Authorization": "Bearer " + token}
        data = request(
            RTT + "/rtt/location",
            dict(code="gb-nr:" + station, timeFrom=iso(lo), timeTo=iso(hi)),
            headers,
        )
        matches = []
        for service in data["services"] if data else []:
            times = service.get("temporalData") or {}
            for key in ("arrival", "departure", "pass"):
                info = times.get(key) or {}
                if (
                    not info.get("isCancelled")
                    and info.get("realtimeActual")
                    and lo <= parse_time(info["realtimeActual"]) <= hi
                ):
                    matches.append(service)
                    break
        limitation = (
            f"At {station}. Schedules and missing reports cannot establish presence."
        )
    window = f"{iso(lo)} to {iso(hi)} · first agreed interval ±{tolerance.seconds} s"
    log[provider] = (
        ("Ran · match" if matches else "No result · no confirmed overlap")
        + " · "
        + window
        + ". "
        + limitation
    )
    if matches:
        return f"{provider} · {event['label']} from {event['start']} s overlaps reported movement · {window}. {limitation}"
