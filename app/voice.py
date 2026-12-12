"""Synthetic-voice evidence. Filled in by the Pellav2 integration."""

from pathlib import Path

MODEL = Path("models/pellav2/model_fp32.onnx")


def available():
    # Not wired into analysis yet: report honestly.
    return False
