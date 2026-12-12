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
        assert data["events"][0]["start"] == 1


def test_live_claims():
    with client.websocket_connect("ws://localhost/live") as ws:
        ws.send_text('{"who":"Jane","notes":"act now"}')
        ws.send_bytes(bytes(32000))
        data = ws.receive_json()
        assert data["verdicts"][0]["status"] == "CAN'T TELL"
        assert data["warnings"] == ["Urgency"]
