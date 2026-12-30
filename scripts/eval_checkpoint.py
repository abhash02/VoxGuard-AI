"""Exploratory comparison using the same held-out files, never used for selection."""

from pathlib import Path

import numpy as np
import pandas as pd

from ml.detector import engine
from ml.evaluation import evaluate, slices
from ml.experiment import clips, save

if __name__ == "__main__":
    data = pd.read_csv("datasets/asv.csv")
    rows = data[(data.split == "test") & data.usable].copy()
    assert engine.load().predict and engine.name == "wav2vec2"
    out = Path("reports/asv-checkpoint")
    out.mkdir(exist_ok=True)
    rows["score"] = [np.mean([engine.score(w) for w in clips(p)]) for p in rows.path]
    result = evaluate(rows.label, rows.score)
    result.update(
        title="ASVspoof LA sample · pretrained",
        model="Wav2Vec2 " + engine.version,
        note="Same sampled LA evaluation files. Unknown overlap with upstream training. Uncalibrated score.",
        groups=slices(rows, 0.5, 0.15),
    )
    rows[["path", "label", "score"]].to_csv(out / "scores.csv", index=False)
    save(out / "metrics.json", result)
    print(result["values"])
