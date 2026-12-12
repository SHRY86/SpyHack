import gzip
import json
from scripts.import_adsb import index
from app.aircraft import nearby
from app.claims import Claims


def test_aircraft_context(tmp_path):
    c = Claims(where="51.5, -0.1", when="2024-01-01T00:00")
    db = tmp_path / "archive.sqlite"
    e = [dict(label="Aircraft", score=0.8, start=30, end=35)]
    assert not nearby(c, [], db) and not nearby(Claims(), e, db)
    with gzip.open(tmp_path / "trace_full_test.json", "wt") as f:
        json.dump(
            {"timestamp": c.utc.timestamp(), "trace": [[34, 51.51, -0.1, 4500]]}, f
        )
    assert index(tmp_path, db) == 1
    assert "Weak context" in nearby(c, e, db)[0]
    assert "No conclusion" in nearby(Claims(where="50,1", when=c.when), e, db)[0]
    assert (
        "No conclusion"
        in nearby(Claims(where=c.where, when="2024-01-01T01:00"), e, db)[0]
    )
