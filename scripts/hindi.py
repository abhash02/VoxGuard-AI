"""Small diagnostic on labeled Hindi training rows, never an official test score."""

import argparse
import json
import random
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

REPO = "SherryT997/IndicTTS-Deepfake-Challenge-Data"
SHA = "57347517658ae989597d8cef303cffb647ed2434"
ROOT = Path("datasets/hindi")


def download():
    ROOT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    items = []
    for start in (22000, 22500, 23000, 23500):
        url = f"https://datasets-server.huggingface.co/rows?dataset={REPO}&config=default&split=train&length=20&offset={start}"
        with urlopen(url, timeout=60) as response:
            rows = json.load(response)["rows"]
        for label in (0, 1):
            valid = [
                r for r in rows if r["row"]["language"] == "Hindi" and r["row"]["is_tts"] == label
            ]
            for r in rng.sample(valid, 4):
                row = r["row"]
                name = str(r["row_idx"]) + ".wav"
                dest = ROOT / name
                src = next(e["src"] for e in row["audio"] if e["type"] == "audio/wav")
                if urlparse(src).hostname != "datasets-server.huggingface.co" or SHA not in src:
                    raise ValueError("Unexpected dataset revision")
                if not dest.exists():
                    with urlopen(src, timeout=60) as response:
                        data = response.read(8000000)
                        if not data.startswith(b"RIFF"):
                            raise ValueError("Expected WAV")
                        dest.write_bytes(data)
                items.append({"id": row["id"], "file": name, "label": label})
                print(name, flush=True)
    (ROOT / "metadata.json").write_text(json.dumps(items, indent=2))


def evaluate_hindi():
    import numpy as np
    import pandas as pd

    from ml.audio import activity, decode, windows
    from ml.detector import engine
    from ml.evaluation import evaluate, slices

    assert engine.load().predict and engine.name == "wav2vec2"
    rows = json.loads((ROOT / "metadata.json").read_text())
    for r in rows:
        wave = decode(ROOT / r["file"])[0]
        flags, quality = activity(wave)
        scores = [] if quality["issues"] else [engine.score(w) for _, w in windows(wave, flags)]
        r["score"] = round(float(np.mean(scores)), 6) if scores else None
        r["duration"] = len(wave) / 16000
        r["language"] = "Hindi"
    df = pd.DataFrame(rows)
    out = Path("reports/hindi")
    out.mkdir(exist_ok=True)
    df.to_csv(out / "scores.csv", index=False)
    scored = df.dropna()
    result = evaluate(scored.label, scored.score)
    result.update(
        model="Wav2Vec2 " + engine.version,
        title="Hindi · IndicTTS diagnostic",
        note=f"32 labeled training rows, {32 - len(scored)} excluded. Speaker independence unknown. Uncalibrated. Not an official challenge score.",
        groups=slices(scored, 0.5, 0.15),
    )
    (out / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(result["values"], result["matrix"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    if parser.parse_args().download:
        download()
    else:
        evaluate_hindi()
