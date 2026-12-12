"""Index readsb trace files from a locally extracted adsb.lol archive."""

import gzip
import json
import sqlite3
import sys
from pathlib import Path
from contextlib import closing
from app.aircraft import DB


def index(folder, path=DB):
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS positions(seconds REAL, lat REAL, lon REAL)"
        )
        for file in folder.rglob("trace*.json*"):
            if not file.is_file():
                continue
            with file.open("rb") as f:
                zipped = f.read(2) == b"\x1f\x8b"
            with (gzip.open if zipped else open)(file, "rb") as f:
                data = json.load(f)
            base = float(data["timestamp"])
            rows = [
                (base + float(row[0]), float(row[1]), float(row[2]))
                for row in data["trace"]
                if row[1] is not None and row[2] is not None
            ]
            db.executemany("INSERT INTO positions VALUES(?,?,?)", rows)
            count += len(rows)
        db.execute("CREATE INDEX IF NOT EXISTS time_idx ON positions(seconds)")
    return count


if __name__ == "__main__":
    print("Indexed points", index(Path(sys.argv[1])))
