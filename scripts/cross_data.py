"""Cross-corpus test only. Each ITW release file is one recording unit."""

from pathlib import Path

import pandas as pd

if __name__ == "__main__":
    base = Path("datasets/pilot")
    df = pd.read_csv(base / "meta.csv")
    df["source"] = "ITW/" + df.file
    df["path"] = df.file.apply(lambda f: (base / f).as_posix())
    df["label"] = df.label.map({"bona-fide": 0, "spoof": 1})
    df["language"] = "English"
    df["condition"] = "original"
    df["generator"] = "unknown"
    df["device"] = "unknown"
    df["dataset"] = "In-the-Wild pilot"
    df.to_csv("datasets/external.csv", index=False)
