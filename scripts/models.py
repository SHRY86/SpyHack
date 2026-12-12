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


SMALL = "https://huggingface.co/Systran/faster-whisper-small.en/resolve/d1d751a5f8271d482d14ca55d9e2deeebbae577f/"
SHERPA = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
FILES.update(
    {
        "whisper-small/config.json": "666a9605530ac1f61fa8177f3702b4dacec9966749e42610839fcc32661d5fae",
        "whisper-small/model.bin": "62b2a45b05ee59acb4a5341b33ee35e041395d378d418a18acfe4c9e768ee37a",
        "whisper-small/tokenizer.json": "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
        "whisper-small/vocabulary.txt": "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
        "diar/wespeaker_en_voxceleb_resnet34_LM.onnx": "ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b",
    }
)
PELLA = "https://huggingface.co/nakas/gpttrace-audio-pellav2-onnx/resolve/f42bb873f62dbc02976a67066e9e64f695a88e31/onnx/"
FILES.update(
    {
        "pellav2/model_fp32.onnx": "82059462aad65da3bf1bc20ffb3a1d9fed18c485a38c66f876012e153dad95da",
        "pellav2/model_fp32.onnx.data": "d067a422430a28589a598e1afa996bf80b00f2fa2c42968c876d7400e4bcaec0",
    }
)
CLAP = "https://huggingface.co/Xenova/clap-htsat-unfused/resolve/c28f2883575e590e04d3146ff0713c2448d691ba/"
FILES.update(
    {
        "clap/audio_model.onnx": "a1c2b43c44f71e0fa841a4b86700886c199bf87699ea45632c4d831bc6c88957",
        "clap/text_model_quantized.onnx": "1a3df8b197e249816e08415fd040434c44762b2eea7eb7bf8a48a0f0bf3c14e5",
        "clap/tokenizer.json": "dc239041d98de27ffc3975473a1a23e3db4c937b23c138c38bbc66588bd247e5",
        "ontology.json": "9c685f4403eecc3ca9be37fd7285cf212feaaea6ff7229d3e7ca89e0d1f2d15d",
    }
)
# Archive members are verified after extraction.
ARCHIVES = {
    "diar/seg.tar.bz2": (
        SHERPA + "speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2",
        "24615ee884c897d9d2ba09bb4d30da6bb1b15e685065962db5b02e76e4996488",
        {
            "sherpa-onnx-pyannote-segmentation-3-0/model.onnx": "220ad67ca923bef2fa91f2390c786097bf305bceb5e261d4af67b38e938e1079",
            "sherpa-onnx-pyannote-segmentation-3-0/LICENSE": "14d7016ad68e7394d6e6b78d96cc2ae431c905287b89674cfdf021e79e62b8ba",
        },
    )
}


def url(name):
    if name == "ontology.json":
        return "https://raw.githubusercontent.com/audioset/ontology/d417d32bf59c711abb5910fd2f76a0eb44697991/ontology.json"
    if name.startswith("clap/"):
        return CLAP + ("onnx/" if name.endswith(".onnx") else "") + Path(name).name
    if name.startswith("pellav2/"):
        return PELLA + Path(name).name
    if name.startswith("whisper-small/"):
        return SMALL + Path(name).name
    if name.startswith("diar/"):
        return SHERPA + "speaker-recongition-models/" + Path(name).name
    if name.startswith("whisper/"):
        return WHISPER + Path(name).name
    if name.startswith("Cnn"):
        return PANN + name
    if name == "panns.csv":
        return "https://raw.githubusercontent.com/qiuqiangkong/audioset_tagging_cnn/d2f4b8c18eab44737fcc0de1248ae21eb43f6aa4/metadata/class_labels_indices.csv"
    return BASE + name


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


if __name__ == "__main__":
    Path("models").mkdir(exist_ok=True)
    for name, digest in FILES.items():
        path = Path("models") / name
        if path.exists() and sha(path) == digest:
            continue
        path.parent.mkdir(exist_ok=True)
        part = path.with_name(path.name + ".part")
        check = hashlib.sha256()
        with urlopen(url(name), timeout=180) as f, open(part, "wb") as out:
            while block := f.read(1 << 20):
                check.update(block)
                out.write(block)
        if check.hexdigest() != digest:
            part.unlink()
            raise RuntimeError(f"Checksum failed for {name}")
        part.rename(path)
    import io
    import tarfile

    for name, (link, digest, members) in ARCHIVES.items():
        base = Path("models") / Path(name).parent
        if all(
            (base / m).exists() and hashlib.sha256((base / m).read_bytes()).hexdigest() == d
            for m, d in members.items()
        ):
            continue
        with urlopen(link, timeout=180) as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Checksum failed for {name}")
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:bz2") as tar:
            for member, d in members.items():
                blob = tar.extractfile(member).read()
                if hashlib.sha256(blob).hexdigest() != d:
                    raise RuntimeError(f"Checksum failed for {member}")
                (base / member).parent.mkdir(parents=True, exist_ok=True)
                (base / member).write_bytes(blob)
