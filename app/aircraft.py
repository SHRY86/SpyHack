"""Weak context only. No attempt to locate a recording."""

import math
from .places import coords
import sqlite3
from pathlib import Path
from contextlib import closing

DB = Path("data/cache/adsb.sqlite")
LABELS = {
    "Aircraft",
    "Aircraft engine",
    "Fixed-wing aircraft, airplane",
    "Helicopter",
    "Jet engine",
}


def nearby(claims, events, path=DB):
    hits = [
        e
        for e in events
        if e["label"] in LABELS and e["score"] >= 0.7 and e.get("eligible", True)
    ]
    if not hits or not claims.where or not claims.utc:
        return []
    try:
        lat, lon = coords(claims.where) or ()
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError
    except ValueError:
        return [
            "Aircraft sound. To check an existing place claim, enter its latitude, longitude."
        ]
    if not path.exists():
        return ["Aircraft sound. Local adsb.lol archive unavailable."]
    try:
        with closing(sqlite3.connect(path)) as db:
            for e in hits:
                t = claims.utc.timestamp()
                for seconds, y, x in db.execute(
                    "SELECT * FROM positions WHERE seconds BETWEEN ? AND ?",
                    (t + e["start"] - 45, t + e["end"] + 45),
                ):
                    a = (
                        math.sin(math.radians(y - lat) / 2) ** 2
                        + math.cos(math.radians(y))
                        * math.cos(math.radians(lat))
                        * math.sin(math.radians(x - lon) / 2) ** 2
                    )
                    if a < math.sin(8 / (2 * 6371)) ** 2:
                        return [
                            f"Aircraft sound at {e['start']} s. An adsb.lol position was within 8 km horizontally and 45 s of the claimed interval. Weak context only. Audibility and source are unknown."
                        ]
    except sqlite3.Error:
        return ["Local aircraft archive could not be read."]
    return [
        "No nearby adsb.lol point found. Coverage may be incomplete. No conclusion."
    ]
