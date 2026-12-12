"""Only fixed public hosts and typed query parameters."""

from datetime import datetime, timedelta, timezone
import json
import os
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import httpx
import numpy as np
from .imports import convert
from .grid import search, reference

CACHE = Path("data/cache")
NESO = "https://api.neso.energy/api/3/action/package_show?id=system-frequency-data"
ELEXON = "https://data.elexon.co.uk/bmrs/api/v1/system/frequency"
WEATHER = "https://archive-api.open-meteo.com/v1/archive"
FAILURES = (
    httpx.HTTPError,
    OSError,
    ValueError,
    KeyError,
    TypeError,
    IndexError,
    StopIteration,
    OverflowError,
    AttributeError,
)


def get_json(url, params=None):
    response = httpx.get(url, params=params, timeout=12, follow_redirects=False)
    response.raise_for_status()
    return response.json()


def download(url, file, redirect=True):
    with httpx.stream("GET", url, timeout=40, follow_redirects=False) as r:
        if redirect and r.is_redirect:
            target = httpx.URL(r.headers["location"])
            if target.scheme != "https" or not target.host.endswith(
                ".r2.cloudflarestorage.com"
            ):
                raise ValueError("Unexpected download host")
            return download(str(target), file, False)
        r.raise_for_status()
        with file.open("wb") as f:
            for chunk in r.iter_bytes():
                if f.tell() + len(chunk) > 110_000_000:
                    raise ValueError("Unexpected size")
                f.write(chunk)


def fetch_month(utc, cache):
    if utc.year < 2020:
        raise ValueError("No verified UTC convention")
    entries = get_json(NESO)["result"]["resources"]
    url = next(
        r["url"]
        for r in entries
        if r["name"].lower().startswith(utc.strftime("%B %Y ").lower())
    )
    if not url.startswith("https://api.neso.energy/dataset/"):
        raise ValueError("Unexpected host")
    cache.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=cache) as tmp:
        root = Path(tmp)
        file = root / "month.csv"
        download(url, file)
        convert(file, root)
        name = f"{utc:%Y-%m}.npy"
        os.replace(root / name, cache / name)


def recent(hum, utc, cache, online):
    # Match only at measured instants. The ENF estimates are centred two seconds in.
    hour = utc.replace(minute=0, second=0, microsecond=0)
    path = cache / f"elexon-{hour:%Y%m%d%H}.json"
    cached = path.exists()
    if cached:
        data = json.loads(path.read_text())
    elif not online:
        return None, "Off"
    else:
        data = get_json(
            ELEXON,
            {
                "from": hour.strftime("%Y-%m-%dT%H:%MZ"),
                "to": (hour + timedelta(minutes=70)).strftime("%Y-%m-%dT%H:%MZ"),
                "format": "json",
            },
        )["data"]
    trace = hum["trace"]
    points = {}
    for row in data:
        index = (
            datetime.fromisoformat(row["measurementTime"]) - utc
        ).total_seconds() - 2
        hz = float(row["frequency"])
        if (
            index.is_integer()
            and 0 <= index < len(trace)
            and 48 < hz < 52
            and trace[int(index)] is not None
        ):
            points[int(index)] = hz
    if not points:
        raise ValueError("No overlap")
    if not cached and hour + timedelta(minutes=75) < datetime.now(timezone.utc):
        cache.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=cache) as tmp:
            f = Path(tmp) / "hour.json"
            f.write_text(json.dumps(data))
            os.replace(f, path)
    pairs = np.array([(trace[i], v) for i, v in points.items()])
    reason = f"Elexon · {len(points)} readings at the claimed time. "
    if len(points) >= 8 and min(pairs.std(axis=0)) > 0.005:
        reason += f"Trend correlation {np.corrcoef(pairs.T)[0, 1]:.3f}. "
    reason += "15-second sampling is too sparse for a firm time verdict."
    return {"reason": reason, "samples": len(points), "reliable": False}, (
        "Cached" if cached else "Ran"
    ) + " · 15-second grid"


def grid_check(hum, utc, online, log, cache=None):
    cache = cache or CACHE
    log.update(NESO="Skipped", Elexon="Skipped")
    if not hum["usable"] or not utc:
        return search(hum, utc)
    path = cache / f"{utc:%Y-%m}.npy"

    def local():
        if path.exists():
            base = utc.replace(day=1, hour=0, minute=0, second=0)
            return search(hum, utc, (base, np.load(path, mmap_mode="r")))
        return search(hum, utc, reference())

    try:
        result = local()
        if "searched" in result:
            log["NESO"] = "Cached month" if path.exists() else "Bundled excerpt"
            return result
    except FAILURES:
        log["NESO"] = "Failed · unreadable cache"
    now = datetime.now(timezone.utc)
    if utc > now:
        return {"reason": "Future time. No reference available."}
    if now - utc < timedelta(days=35):
        try:
            result, log["Elexon"] = recent(hum, utc, cache, online)
            if result:
                return result
        except FAILURES:
            log["Elexon"] = "Failed or no overlapping samples"
    if not online:
        log["NESO"] = "Off · no complete local coverage"
    else:
        try:
            fetch_month(utc, cache)
            result = local()
            log["NESO"] = (
                "Ran · downloaded month"
                if "searched" in result
                else "Incomplete coverage"
            )
            return result
        except FAILURES:
            log["NESO"] = "Failed · unavailable month or unusable CSV"
    return {"reason": "No complete GB reference for that interval."}


def weather(utc, coords, online, log):
    log["Open-Meteo"] = "Needs a place and UTC time"
    if not utc or not coords:
        return None
    if not online:
        log["Open-Meteo"] = "Off · public lookups disabled"
        return None
    if utc > datetime.now(timezone.utc) - timedelta(days=5):
        log["Open-Meteo"] = "Skipped · allow five days for historical coverage"
        return None
    end = utc.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    date = end.date().isoformat()
    try:
        data = get_json(
            WEATHER,
            dict(
                latitude=round(coords[0], 2),
                longitude=round(coords[1], 2),
                start_date=date,
                end_date=date,
                hourly="rain,precipitation,snowfall",
                timezone="UTC",
            ),
        )
        hourly = data["hourly"]
        idx = hourly["time"].index(end.strftime("%Y-%m-%dT%H:%M"))
        values = {
            k: float(hourly[k][idx]) for k in ("rain", "precipitation", "snowfall")
        }
        if not all(math.isfinite(v) and v >= 0 for v in values.values()):
            raise ValueError
        log["Open-Meteo"] = "Ran · hourly reanalysis, CC BY 4.0"
        return dict(**values, end=end.isoformat())
    except FAILURES:
        log["Open-Meteo"] = "Failed or missing hourly values"
        return None
