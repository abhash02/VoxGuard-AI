"""Prepare an audited recording manifest. Paths relative to the repository."""

import argparse
import hashlib
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from .audio import activity, decode, windows

PARTS = ("train", "val", "test")
REQUIRED = [
    "path",
    "label",
    "speaker",
    "source",
    "generator",
    "dataset",
    "language",
    "device",
    "condition",
]


def load(path):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if set(REQUIRED) - set(df):
        raise ValueError(f"Expected fields {REQUIRED}")
    for col in REQUIRED:
        df[col] = df[col].str.strip()
        if df[col].eq("").any():
            raise ValueError("Blank " + col)
    if not set(df.label) <= {"0", "1"}:
        raise ValueError("Use 0 for real and 1 for synthetic")
    df.label = df.label.astype(int)
    for col in ("speaker", "source"):
        if df[col].str.lower().isin(["unknown", "-", "n/a", "none", "nan"]).any():
            raise ValueError("Missing provenance in " + col)
    return df


def check(df, strict=False):
    if set(df.split) != set(PARTS):
        raise ValueError("Need train, val and test")
    for col in ["path", "speaker", "source", "pcm_hash"]:
        if col in df and df.groupby(col).split.nunique().max() > 1:
            raise ValueError("Leakage across splits in " + col)
    for part in PARTS:
        if set(df[df.split == part].label) != {0, 1}:
            raise ValueError("Both labels required in " + part)
    if strict:
        gen = df[df.label == 1]
        if (
            gen.generator.str.lower().isin(["-", "unknown", "none", "n/a"]).any()
            or gen.groupby("generator").split.nunique().max() > 1
        ):
            raise ValueError("Missing or overlapping generator family")
    return df


def partition(df, strict=False):
    """Connected components keep transitive source/speaker links together."""
    parents = list(range(len(df)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for col in ["speaker", "source", "pcm_hash"] + (["generator"] if strict else []):
        if col not in df:
            continue
        for ids in (df[df.label == 1] if col == "generator" else df).groupby(col).groups.values():
            for i in ids:
                parents[root(i)] = root(ids[0])
    groups = [root(i) for i in range(len(df))]
    for seed in range(42, 142):
        left, right = next(
            GroupShuffleSplit(1, test_size=0.30, random_state=seed).split(df, groups=groups)
        )
        val, test = next(
            GroupShuffleSplit(1, test_size=0.50, random_state=seed).split(
                right, groups=[groups[i] for i in right]
            )
        )
        df["split"] = "train"
        df.loc[right[val], "split"] = "val"
        df.loc[right[test], "split"] = "test"
        try:
            return check(df, strict)
        except ValueError:
            continue
    raise ValueError(
        "Cannot separate groups and maintain both labels. Supply more data or official splits."
    )


def audit(df, strict=False):
    flags = []
    for row in df.itertuples():
        x, _, _ = decode(Path(row.path).resolve())
        mask, q = activity(x)
        ok = not q["issues"] and next(windows(x, mask), None) is not None
        flags.append((hashlib.sha256(x.tobytes()).hexdigest(), len(x) / 16000, ok))
    df[["pcm_hash", "duration", "usable"]] = pd.DataFrame(flags, index=df.index)
    if df.groupby("pcm_hash").label.nunique().max() > 1:
        raise ValueError("Conflicting labels for identical decoded audio")
    return check(df, strict) if "split" in df else partition(df, strict)


def asv(root, mapping):
    """ASVspoof LA CM protocol, retaining the official allocation."""
    meta = pd.read_csv(mapping, dtype=str, keep_default_na=False).set_index(
        "utterance", verify_integrity=True
    )
    rows = []
    for subset, part in zip(("train", "dev", "eval"), PARTS, strict=False):
        (protocol,) = root.rglob(f"ASVspoof2019.LA.cm.{subset}.*.txt")
        for line in protocol.read_text().splitlines():
            spk, name, _, attack, truth = line.split()
            if truth not in ("bonafide", "spoof"):
                raise ValueError(truth)
            path = root / f"ASVspoof2019_LA_{subset}" / "flac" / (name + ".flac")
            m = meta.loc[name]
            rows.append(
                dict(
                    path=str(path),
                    label=int(truth == "spoof"),
                    speaker=spk,
                    source=m.source,
                    generator=m.generator,
                    attack=attack,
                    dataset="ASVspoof19LA",
                    language="English",
                    device="unknown",
                    condition="original",
                    split=part,
                )
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("--output", default="datasets/manifest.csv")
    p.add_argument("--asv-map")
    p.add_argument("--strict-generators", action="store_true")
    args = p.parse_args()
    df = asv(args.input, args.asv_map) if args.asv_map else load(args.input)
    prepared = audit(df, args.strict_generators)
    prepared.to_csv(args.output, index=False)
    print(prepared.groupby(["split", "label", "usable"]).size())
