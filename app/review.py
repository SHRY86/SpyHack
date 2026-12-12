from datetime import datetime
import numpy as np


def review(x, meta, claims):
    findings = []
    if meta.get("created") and claims.utc:
        try:
            stamp = datetime.fromisoformat(meta["created"])
            if stamp.tzinfo and abs((stamp - claims.utc).total_seconds()) > 3600:
                findings.append(
                    "Container creation differs from the claim by over an hour. Exporting a copy can change it."
                )
        except ValueError:
            findings.append("Unreadable container date.")
    for start in range(0, len(x), 480000):
        jumps(x[start : start + 480001], start, findings)
        if len(findings) >= 10:
            break
    return findings[:10]


def jumps(x, start, findings):
    d = np.abs(np.diff(x))
    width = 800
    windows = d[: len(d) // width * width].reshape(-1, width)
    peak = windows.max(axis=1)
    rms = np.sqrt((windows**2).mean(axis=1))
    for i in np.flatnonzero((peak > 0.12) & (peak > 12 * rms))[:10]:
        t = (start + i * width + np.argmax(windows[i]) + 1) / 16000
        findings.append(
            f"Sudden jump at {t:.3f} s. Possible cut, click or natural transient."
        )
    return findings
