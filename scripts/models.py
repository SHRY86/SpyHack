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
if __name__ == "__main__":
    Path("models").mkdir(exist_ok=True)
    for name, digest in FILES.items():
        path = Path("models") / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            continue
        with urlopen(BASE + name, timeout=90) as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Checksum failed for {name}")
        path.write_bytes(data)
