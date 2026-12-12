import io
import wave
import numpy as np
from .test_api import client
from app.media import RATE


def wav(samples=None):
    if samples is None:
        samples = np.sin(2 * np.pi * 440 * np.arange(RATE) / RATE) * 0.5
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", ""))
        audio.writeframes((samples * 32767).astype("<i2").tobytes())
    return data.getvalue()


def test_upload():
    result = client.post("/analyse", content=wav()).json()
    assert result["meta"]["seconds"] == 1
    assert len(result["meta"]["sha256"]) == 64
    assert client.post("/analyse", content=b"bad").status_code == 422
    assert (
        client.post(
            "/analyse", content=wav(), headers={"origin": "https://elsewhere.com"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/analyse", content=wav(), headers={"content-length": "99000000"}
        ).status_code
        == 413
    )


def test_views():
    assert "spectrogram" in client.get("/").text.lower()
    data = client.post("/analyse", content=wav()).json()
    assert max(data["wave"]) == 0.5
    assert np.argmax(data["spectrum"][0]) == 7


def test_yamnet():
    from app.sounds import tag

    hits = tag(np.zeros(3 * RATE, np.float32))
    assert hits[0]["label"] == "Silence" and hits[0]["end"] == 3


def test_generated_demo():
    blob = client.get("/demo.wav").content
    d = client.post(
        "/analyse",
        content=blob,
        headers={"x-claims": '{"event":"Music","when":"2022-01-01T00:05"}'},
    ).json()
    assert d["grid"]["offset"] == 0
    assert [v["status"] for v in d["verdicts"]] == ["SUPPORTED", "SUPPORTED"]


def test_video_with_aac_audio():
    import av

    buf = io.BytesIO()
    with av.open(buf, "w", format="mp4") as out:
        out.metadata["location"] = "+53.8000-001.5500/"
        out.metadata["creation_time"] = "2024-01-01T00:15:00Z"
        video = out.add_stream("mpeg4", rate=1)
        video.width = video.height = 64
        audio = out.add_stream("aac", rate=RATE)
        audio.layout = "mono"
        frame = av.VideoFrame.from_ndarray(
            np.zeros((64, 64, 3), dtype=np.uint8), format="rgb24"
        )
        out.mux(video.encode(frame))
        out.mux(video.encode())
        sound = av.AudioFrame.from_ndarray(
            np.zeros((1, RATE), dtype=np.int16), format="s16", layout="mono"
        )
        sound.sample_rate = RATE
        out.mux(audio.encode(sound))
        out.mux(audio.encode())
    data = client.post(
        "/analyse", content=buf.getvalue(), headers={"x-claims": '{"where":"Leeds"}'}
    ).json()
    meta = data["meta"]
    assert data["areas"][0]["area"] == "Leeds"
    assert data["verdicts"][0]["status"] == "LIKELY"
    assert "DATE" in data["evidence"]
    assert meta["video"] and meta["codec"] == "aac"
