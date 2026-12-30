import json
from pathlib import Path

import numpy as np
import pandas as pd

from ml.audio import SR, activity, command, decode, unpack, windows
from ml.detector import engine
from ml.evaluation import evaluate, slices


def variants(x, rng):
    yield "original", x
    yield (
        "noise15",
        (x + rng.normal(size=len(x)) * np.sqrt(np.mean(x * x)) * 10 ** (-15 / 20)).astype(
            "float32"
        ),
    )
    import tempfile

    import soundfile as sf

    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "audio.wav"
        sf.write(src, x, SR)
        enc = command(
            ["ffmpeg", "-v", "error", "-i", str(src), "-b:a", "64k", "-f", "mp3", "pipe:1"]
        )
        yield "mp3", unpack(enc, "mp3")[0]


def main():
    folder = Path("datasets/pilot")
    dest = Path("reports/pilot")
    dest.mkdir(exist_ok=True, parents=True)
    assert engine.name == "wav2vec2" and engine.load().predict, (
        "Run scripts/download_model.py first"
    )
    rows = []
    rng = np.random.default_rng(42)
    data = pd.read_csv(folder / "meta.csv")
    for record in data.itertuples():
        signal, _, _ = decode(folder / record.file)
        for condition, x in variants(signal, rng):
            flags, q = activity(x)
            values = [] if q["issues"] else [engine.score(w) for _, w in windows(x, flags)]
            row = dict(
                condition=condition,
                file=record.file,
                label=int(record.label == "spoof"),
                duration=len(x) / SR,
                length="short" if len(x) < 3 * SR else "3 seconds or longer",
                score=round(float(np.mean(values)), 6) if values else None,
            )
            print(row, flush=True)
            rows.append(row)
    frame = pd.DataFrame(rows)
    frame.to_csv(dest / "scores.csv", index=False)
    for condition, subset in frame.groupby("condition"):
        save_metrics(subset.dropna(), data, condition)


def save_metrics(valid, data, condition):
    dest = Path("reports/pilot" + ("" if condition == "original" else "-" + condition))
    dest.mkdir(exist_ok=True)
    frame = data
    metrics = evaluate(valid.label, valid.score)
    metrics.update(
        title="In-the-Wild · exploratory pilot · " + condition,
        model="Wav2Vec2 " + engine.version,
        note=f"Fixed seed 42 · 16 per class · {data.speaker.nunique()} speakers sampled · {len(frame) - len(valid)} audio exclusions. Training overlap unknown. Uncalibrated, provisional threshold.",
        groups=slices(valid, 0.5, 0.15),
    )
    (dest / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf8")
    print(metrics["values"], metrics["matrix"])


if __name__ == "__main__":
    main()
