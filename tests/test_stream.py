import json
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from scripts.convert_manifest import convert


def test_progress(monkeypatch):
    def fake(file, claims, online, ai, progress, **options):
        assert file.read() == b"a" and not online and not ai
        progress(20, "Testing")
        progress(94, "View", np.zeros(256004))
        return {"done": True}

    monkeypatch.setattr("app.stream.analyse", fake)
    response = TestClient(app, base_url="http://localhost").post(
        "/stream", content=b"a"
    )
    first, a, b, last = map(json.loads, response.text.splitlines())
    assert first["percent"] == 20 and a["start"] == 0 and b["start"] == 256000
    assert last["result"]["done"]


def test_convert(tmp_path):
    src = tmp_path / "original"
    dst = tmp_path / "converted"
    item = dict(
        split="tune",
        file="sample",
        claims=[dict(text="Test", truth=True)],
        place="private",
    )
    src.write_text(json.dumps(dict(recordings=[item])))
    convert(src, dst)
    row = json.loads(dst.read_text())[0]
    assert row["claims"] == {"notes": "Test"} and row["ground_truth"] == item
