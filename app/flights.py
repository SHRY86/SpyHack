"""Optional live flight snapshots from adsb.lol (keyless tier, ODbL 1.0).

Sends only a location rounded to 0.01° (about 1 km) and a radius. Experimental: a nearby
aircraft in a snapshot is weak context for an aircraft sound, never proof of place.
"""

import time

import httpx

API = "https://api.adsb.lol/v2/point/{lat}/{lon}/{radius}"
ATTRIBUTION = "Aircraft data: adsb.lol, ODbL 1.0"
FIELDS = ("hex", "flight", "lat", "lon", "alt_baro", "gs", "track", "dst", "dir", "seen_pos")


def rounded(lat, lon):
    lat, lon = float(lat), float(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude or longitude out of range.")
    return round(lat, 2), round(lon, 2)


def snapshot(lat, lon, radius_nm=10, client=httpx):
    lat, lon = rounded(lat, lon)
    radius = int(min(25, max(1, radius_nm)))
    response = client.get(API.format(lat=lat, lon=lon, radius=radius), timeout=8, follow_redirects=False)
    if response.status_code == 429:
        raise ValueError("adsb.lol rate limit reached (keyless tier: 500 requests a day).")
    response.raise_for_status()
    body = response.json()
    aircraft = []
    for a in body.get("ac") or []:
        if a.get("lat") is None or a.get("lon") is None:
            continue
        row = {k: a.get(k) for k in FIELDS}
        row["flight"] = (row["flight"] or "").strip()
        aircraft.append(row)
    aircraft.sort(key=lambda a: a.get("dst") if a.get("dst") is not None else 999)
    return {
        "time": (body.get("now") or time.time() * 1000) / 1000,
        "point": [lat, lon],
        "radius_nm": radius,
        "aircraft": aircraft[:50],
        "total": len(aircraft),
        "attribution": ATTRIBUTION,
    }


def nearest(snapshots, t, within=45):
    """Closest aircraft in the snapshot nearest in time to t (unix seconds)."""
    best = min(snapshots, key=lambda s: abs(s["time"] - t), default=None)
    if not best or abs(best["time"] - t) > within or not best["aircraft"]:
        return None
    return {**best["aircraft"][0], "snapshot_age": round(abs(best["time"] - t), 1)}
