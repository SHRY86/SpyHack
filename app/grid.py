from datetime import datetime, timedelta, timezone
from pathlib import Path
from functools import cache
import numpy as np

BEGIN = datetime(2022, 1, 1, tzinfo=timezone.utc)


@cache
def reference():
    values = np.loadtxt("data/gb.csv", skiprows=1, delimiter=",", usecols=1)
    return BEGIN, values


def search(hum, utc, source=None, window=3600, label="NESO GB"):
    if not hum["usable"]:
        return {"reason": "Grid comparison skipped. " + hum["reason"]}
    if utc is None:
        return {"reason": "Enter an exact UTC start to check against GB grid data."}
    base, values = source or reference()
    path = Path(f"data/cache/{utc:%Y-%m}.npy")
    if not source and path.exists():
        base = utc.replace(day=1, hour=0, minute=0, second=0)
        values = np.load(path, mmap_mode="r")
    anchor = int((utc - base).total_seconds())
    trace = np.asarray(hum["trace"], dtype=float)
    n = len(trace)
    if (
        anchor < 0
        or anchor + n + 3 > len(values)
        or not np.isfinite(values[anchor : anchor + n + 3]).all()
    ):
        return {
            "reason": "No complete NESO coverage for that time. Import the relevant month."
        }
    start = max(0, anchor - window)
    end = min(len(values), anchor + window + n + 3)
    smooth = np.convolve(values[start:end], [0.07, 0.43, 0.43, 0.07], "valid")
    windows = np.lib.stride_tricks.sliding_window_view(smooth, n)
    ok = np.isfinite(trace)
    x = trace[ok]
    y = windows[:, ok]
    xc = x - x.mean()
    yc = y - y.mean(axis=1, keepdims=True)
    r = (yc * xc).sum(axis=1) / np.maximum(
        np.linalg.norm(xc) * np.linalg.norm(yc, axis=1), 1e-10
    )
    # Reward matching short-term drift, even when unrelated windows share a trend.
    dx, dy = np.diff(x), np.diff(y, axis=1)
    drift = (dy * dx).sum(axis=1) / np.maximum(
        np.linalg.norm(dx) * np.linalg.norm(dy, axis=1), 1e-10
    )
    r = 0.7 * r + 0.3 * drift
    r = np.nan_to_num(r, nan=-1)
    best = int(np.argmax(r))
    alternatives = r[abs(np.arange(len(r)) - best) > 30]
    second = float(max(alternatives, default=1))
    rmse = float(np.sqrt(np.mean((y[best] - x) ** 2)))
    reliable = bool(r[best] >= 0.92 and r[best] - second >= 0.08 and rmse < 0.02)
    # A later, well-matched background source cannot establish a missing onset.
    onset = bool(ok[:5].all())
    if not onset:
        reliable = False
    candidate = base + timedelta(seconds=start + best)
    offset = start + best - anchor
    reason = f"{label} · best weighted correlation {r[best]:.3f}, next {second:.3f}. "
    if not onset:
        reason += (
            "Hum does not cover the start. A later source cannot date the opening."
        )
    elif reliable:
        reason += f"Closest start {candidate:%Y-%m-%d %H:%M:%S} UTC ({offset:+d} s). Grid timing cannot establish location or authenticity."
    else:
        reason += "No distinctive match."
    return dict(
        reliable=reliable,
        offset=offset,
        correlation=round(float(r[best]), 4),
        rmse=round(rmse, 5),
        runner_up=round(second, 4),
        reason=reason,
        searched=[
            (base + timedelta(seconds=i)).isoformat() for i in [start, end - n - 3]
        ],
    )
