"""Experimental grid race: compare the hum trace with GB (NESO) and Continental Europe
(Energy-Charts, Fraunhofer ISE Freiburg) over a longer window. Idea from Provenance
(github.com/jdak907/provenance, MIT); implementation is our own and reuses app/grid.search.

A grid match can suggest which synchronous grid and when; it never identifies a town.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import numpy as np

from .grid import search

CE_API = "https://api.energy-charts.info/v2/frequency"
CE_CREDIT = "Grid frequency RG Continental Europe: energy-charts.info (Fraunhofer ISE), CC BY 4.0"
CACHE = Path("data/cache")


def ce_reference(start, end, cache=CACHE, client=httpx):
    """1 s Continental Europe frequency between start and end (max 3 days), cached by day."""
    start = start.replace(minute=0, second=0, microsecond=0)
    hours = int((end - start).total_seconds() // 3600) + 1
    values = np.full(hours * 3600, np.nan)
    day = start.replace(hour=0)
    while day < end:
        path = cache / f"ce-{day:%Y%m%d}.npy"
        if path.exists():
            block = np.load(path)
        else:
            r = client.get(
                CE_API,
                params={"region": "DE-Freiburg", "start": f"{day:%Y-%m-%d}T00:00Z", "end": f"{day + timedelta(days=1):%Y-%m-%d}T00:00Z"},
                timeout=40,
                follow_redirects=False,
            )
            r.raise_for_status()
            block = np.full(86400, np.nan)
            for row in r.json().get("data", []):
                t = datetime.fromisoformat(row["timestamp"]).astimezone(timezone.utc)
                i = int((t - day).total_seconds())
                v = row.get("values", {}).get("frequency")
                if 0 <= i < 86400 and v is not None:
                    block[i] = v
            if np.isfinite(block).mean() > 0.5 and day + timedelta(days=1) < datetime.now(timezone.utc):
                cache.mkdir(parents=True, exist_ok=True)
                np.save(path, block)
        a = int((day - start).total_seconds())
        lo, hi = max(0, a), min(len(values), a + 86400)
        values[lo:hi] = block[lo - a : hi - a]
        day += timedelta(days=1)
    return start, values


def race(hum, utc, window, references):
    """references: {grid: (base, values)}. Returns per-grid matches and a cautious decision."""
    results = {}
    for name, ref in references.items():
        results[name] = search(hum, utc, ref, window=window, label=name)
    scored = {k: v for k, v in results.items() if "correlation" in v}
    if len(scored) < 2:
        return {"grids": results, "decision": "Not determined", "reason": "Fewer than two grids had coverage."}
    ranked = sorted(scored.items(), key=lambda kv: -kv[1]["correlation"])
    (top, a), (_, b) = ranked[0], ranked[1]
    margin = a["correlation"] - b["correlation"]
    if a.get("reliable") and margin >= 0.1:
        decision = f"Best supported: {top} grid"
        reason = f"{top} matched at r={a['correlation']:.3f}, {margin:.3f} above the next grid. Experimental."
    else:
        decision = "Not determined"
        reason = f"No grid stood out (best r={a['correlation']:.3f}, margin {margin:.3f})."
    return {"grids": results, "decision": decision, "reason": reason, "best": top if decision != "Not determined" else None}


def run(hum, utc, basis, online, log):
    """Race GB and CE when an approximate time is known. Exact times search ±1 h, otherwise ±24 h."""
    log["Grid race"] = "Skipped · needs public lookups, usable hum and a time"
    if not online or not hum.get("usable") or not utc:
        return None
    window = 3600 if basis == "entered time" else 86400
    refs = {}
    unavailable = []
    try:
        refs["Continental Europe"] = ce_reference(utc - timedelta(seconds=window + 60), utc + timedelta(seconds=window + 600))
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        unavailable.append("Energy-Charts unavailable")
    month = CACHE / f"{utc:%Y-%m}.npy"
    if month.exists():
        try:
            ref = np.load(month, mmap_mode="r")
            if ref.ndim != 1:
                raise ValueError
            refs["GB"] = (utc.replace(day=1, hour=0, minute=0, second=0, microsecond=0), ref)
        except (OSError, ValueError, EOFError):
            unavailable.append("GB cache unreadable")
    else:
        unavailable.append("GB month not cached")
    out = race(hum, utc, window, refs)
    log["Grid race"] = f"Ran · {', '.join(refs) or 'no references'} · ±{window // 3600} h · experimental · {CE_CREDIT}"
    if unavailable:
        log["Grid race"] += " · " + " · ".join(unavailable)
    return out
