"""Convert a local post-2020 NESO dtm,f CSV to a monthly array, retaining gaps."""

import calendar
import csv
from pathlib import Path
from datetime import datetime
import sys
import numpy as np


def convert(source, directory):
    base = None
    with open(source, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            stamp = datetime.fromisoformat(row["dtm"])
            if not base:
                base = stamp.replace(day=1, hour=0, minute=0, second=0)
                values = np.full(
                    calendar.monthrange(base.year, base.month)[1] * 86400, np.nan
                )
            idx = int((stamp - base).total_seconds())
            if not 0 <= idx < len(values) or np.isfinite(values[idx]):
                raise ValueError("Expected one month without duplicate seconds.")
            hz = float(row["f"])
            if 48 < hz < 52:
                values[idx] = hz
    if not base:
        raise ValueError("Empty CSV")
    directory.mkdir(parents=True, exist_ok=True)
    np.save(directory / f"{base:%Y-%m}.npy", values)


if __name__ == "__main__":
    convert(sys.argv[1], Path("data/cache"))
