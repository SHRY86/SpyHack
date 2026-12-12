import base64
import numpy as np
from app.audio_view import pack
from app.media import decode
from .test_api import client
from .test_media import wav


def test_full_signal():
    x = np.zeros(16000 * 3, dtype=np.float32)
    x[37] = 0.8
    x[-1] = -0.6
    data = pack(x)
    samples, _ = decode(base64.b64decode(data["audio"]))
    assert np.allclose(samples, x, atol=1 / 32768)
    bins = np.frombuffer(base64.b64decode(data["bins"]), np.uint8).reshape(-1, 256)
    assert bins[0].max() > 0 and bins[-1].max() > 0 and not bins[20].any()


def test_listening_only():
    raw = wav()
    for mode in ("tonal", "transient"):
        response = client.post("/listen/" + mode, content=raw)
        assert response.headers["content-type"] == "audio/wav"
        assert len(decode(response.content)[0]) == 16000
    assert client.post("/listen/other", content=raw).status_code == 422
    assert (
        client.post(
            "/listen/tonal", headers={"origin": "https://elsewhere.org"}, content=raw
        ).status_code
        == 403
    )
