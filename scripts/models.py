"""Install only verified assets. See README for attribution."""

import hashlib
from pathlib import Path
from urllib.request import urlopen

BASE = "https://huggingface.co/audiomagic/yamnet-onnx/resolve/f25b741c2f0bdc6d7e6db24b5fddda23347dbafd/"
FILES = {
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    "yamnet.onnx": "d3835ffbbd4a1bb3e777f0ca217b5007907f5171dd5d17c4236b95b2af8f908e",
    "yamnet_class_map.csv": "cdf24d193e196d9e95912a2667051ae203e92a2ba09449218ccb40ef787c6df2",
}
WHISPER = "https://huggingface.co/Systran/faster-whisper-tiny.en/resolve/0d3d19a32d3338f10357c0889762bd8d64bbdeba/"
PANN = "https://huggingface.co/pranjal-pravesh/PANNs_CNN14_ONNX/resolve/bafe3efef3ea1ea7577ee915ac1407029eef339b/"
FILES.update(
    {
        "whisper/config.json": "14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5",
        "whisper/model.bin": "1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a",
        "whisper/tokenizer.json": "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
        "whisper/vocabulary.txt": "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
        "Cnn14_16k.onnx": "ad56b79861aaecc29a27e3e47923954de81418a181135f4d94de8d1a15e0fa9c",
        "Cnn14_16k.onnx.data": "d95f724232bb60b78c8e9ef3e031a599e00be33e8347fbbd6472f6e1348e6a8b",
        "panns.csv": "cdd1049833c4b86127c2773ac0d14a2754b6a6d0d1798002ed5c66e699708429",
    }
)


def url(name):
    if name.startswith("whisper/"):
        return WHISPER + Path(name).name
    if name.startswith("Cnn"):
        return PANN + name
    if name == "panns.csv":
        return "https://raw.githubusercontent.com/qiuqiangkong/audioset_tagging_cnn/d2f4b8c18eab44737fcc0de1248ae21eb43f6aa4/metadata/class_labels_indices.csv"
    return BASE + name


if __name__ == "__main__":
    Path("models").mkdir(exist_ok=True)
    for name, digest in FILES.items():
        path = Path("models") / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            continue
        path.parent.mkdir(exist_ok=True)
        with urlopen(url(name), timeout=180) as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Checksum failed for {name}")
        path.write_bytes(data)
