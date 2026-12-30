"""Fetch only the pinned classifier and its preprocessing metadata."""

import hashlib
import json
import shutil
from pathlib import Path
from urllib.request import urlopen

REPO = "mo-thecreator/Deepfake-audio-detection"
REV = "e4d9874b493362149cec96ced85f00b00b1a04c0"
DIGEST = "6eaf9d5638b6e32ffa93ba784523d664d37d4105021e83dedcdd5f99a2505f25"
ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "ml/checkpoints/wav2vec2"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    MODEL.mkdir(parents=True, exist_ok=True)
    for name in ("config.json", "preprocessor_config.json", "README.md", "model.safetensors"):
        dest = MODEL / name
        if name.endswith("safetensors") and dest.exists() and digest(dest) == DIGEST:
            continue
        part = dest.with_suffix(".part")
        print("Fetching", name, flush=True)
        with (
            urlopen(f"https://huggingface.co/{REPO}/resolve/{REV}/{name}", timeout=120) as src,
            part.open("wb") as out,
        ):
            shutil.copyfileobj(src, out, 1024 * 1024)
        if name.endswith("safetensors") and digest(part) != DIGEST:
            raise ValueError("Checkpoint integrity check failed")
        if name.endswith("json"):
            print(json.loads(part.read_text()).get("id2label") or part.read_text())
        part.replace(dest)
    print("Verified", REPO, REV)


if __name__ == "__main__":
    main()
