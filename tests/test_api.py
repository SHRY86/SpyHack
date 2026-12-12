from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app, base_url="http://localhost")


def test_local():
    assert client.get("/health").json()["status"] == "ready"
    assert client.get("/health", headers={"host": "outside.example"}).status_code == 400


def test_live():
    import hashlib

    with client.websocket_connect("ws://localhost/live") as ws:
        for i in range(1, 6):
            ws.send_bytes(bytes(32000))
            data = ws.receive_json()
            assert data["seconds"] == i and data["warning"]
            assert data["sha256"] == hashlib.sha256(bytes(32000 * i)).hexdigest()
        # The fast path labels the latest two seconds.
        assert data["events"][0]["start"] == 3 and data["type"] == "tick" and "delay" in data


def test_live_claims():
    with client.websocket_connect("ws://localhost/live") as ws:
        ws.send_text('{"who":"Jane","notes":"act now"}')
        ws.send_bytes(bytes(32000))
        data = ws.receive_json()
        assert data["verdicts"][0]["status"] == "CAN'T TELL"
        assert data["warnings"] == ["Urgency"]


def test_readme_links_are_relative():
    from pathlib import Path
    import re

    for file in (Path("README.md"), Path("data/README.md")):
        links = re.findall(r"\]\(([^)]+)\)", file.read_text())
        assert links
        for url in links:
            assert ":" not in url and not url.startswith("/")
            assert (file.parent / url.split("#")[0]).exists()


def test_rescore_and_capabilities():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app, base_url="http://localhost")
    rows = [{"start": 0, "end": 2, "text": "I'm from your bank, please read me the one-time passcode.", "speaker": "Speaker 1"}]
    r = client.post("/rescore", json={"transcript": rows})
    assert r.status_code == 200 and r.json()["level"] == "HIGH"
    assert client.post("/rescore", json={"nope": 1}).status_code == 422
    assert client.post("/rescore", json={"transcript": rows}, headers={"origin": "http://evil.example"}).status_code == 403
    caps = client.get("/capabilities").json()
    assert "Local AI" in caps["local"] and "Cloud AI" in caps["online"]
