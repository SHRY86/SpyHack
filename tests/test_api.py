from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_local():
    assert client.get("/health").json()["status"] == "ready"
    assert client.get("/health", headers={"host": "outside.example"}).status_code == 400
