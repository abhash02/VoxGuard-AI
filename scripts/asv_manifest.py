"""Resolve source IDs with ASVspoof's VCTK mapping and audit a protocol subset."""

import argparse
import hashlib
import tarfile
from pathlib import Path

import pandas as pd

from ml.data import audit, check


def protocol(root):
    rows = []
    for part, split in [("train", "train"), ("dev", "val"), ("eval", "test")]:
        (path,) = root.rglob(f"ASVspoof2019.LA.cm.{part}.*.txt")
        for line in path.read_text().splitlines():
            _, key, _, attack, truth = line.split()
            if truth not in ("bonafide", "spoof"):
                raise ValueError("Unexpected protocol label")
            file = root / f"ASVspoof2019_LA_{part}" / "flac" / (key + ".flac")
            rows.append(
                dict(path=file.as_posix(), split=split, label=int(truth == "spoof"), attack=attack)
            )
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, help="Unpacked LA folder for full corpus")
    args = parser.parse_args()
    with tarfile.open("datasets/map.tar.gz") as archive:
        meta = pd.read_csv(
            archive.extractfile("ASVspoof2019_LA_VCTK_MetaInfo.tsv"),
            sep="\t",
            index_col=0,
            keep_default_na=False,
        )
    df = protocol(args.root) if args.root else pd.read_csv("datasets/la/protocol.csv")
    ids = set()
    seen = set()
    rows = []
    for split in ["train", "val", "test"]:
        speakers = set()
        sources = set()
        for r in df[df.split == split].itertuples():
            key = Path(r.path).stem
            m = meta.loc[key]
            speaker = m.TTS_VC_target_speaker if r.label else m.VCTK_ID.split("_")[0]
            source = m.VC_source_VCTK_ID if r.label else m.VCTK_ID
            if source == "-":
                if m.TTS_text in ("-", ""):
                    print("Excluding unresolved source", key)
                    continue
                source = "text-" + hashlib.sha256(m.TTS_text.strip().lower().encode()).hexdigest()
            people = {speaker}
            if not source.startswith("text-"):
                people.add(source.split("_")[0])
            if source in seen or people & ids or "-" in people:
                print("Excluding ambiguous or linked recording", key)
                continue
            speakers.update(people)
            sources.add(source)
            rows.append(
                dict(
                    path=r.path,
                    speaker=speaker,
                    source=source,
                    generator=r.attack,
                    dataset="ASVspoof19LA filtered" if args.root else "ASVspoof19LA sample",
                    condition="original",
                    language="English",
                    device="unknown",
                    split=split,
                    label=r.label,
                )
            )
        ids.update(speakers)
        seen.update(sources)
    data = check(pd.DataFrame(rows))
    print(data.groupby(["split", "label"]).size(), flush=True)
    print(data.groupby("split").generator.unique(), flush=True)
    if not all(Path(p).exists() for p in df.path):
        raise ValueError("Finish scripts.asv_sample before auditing")
    data = audit(data)
    data.to_csv("datasets/manifest.csv" if args.root else "datasets/asv.csv", index=False)
    print(data.groupby(["split", "label", "usable"]).size())


if __name__ == "__main__":
    main()
