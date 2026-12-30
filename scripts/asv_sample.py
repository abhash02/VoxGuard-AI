"""Small academic pilot from ASVspoof 2019 LA, doi:10.7488/ds/2555."""

import csv
import random
import re
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .pilot_data import RangeFile

URL = "https://datashare.ed.ac.uk/server/api/core/bitstreams/a9f87c35-f055-4015-80e2-2fdff0d46269/content"
SIZE = 7640952520
OUT = Path("datasets/la")


def fetch(info):
    dest = OUT / Path(info.filename).name
    if dest.exists() and zipfile.crc32(dest.read_bytes()) == info.CRC:
        return
    f = RangeFile(URL, SIZE, info.compress_size + 1024)
    f.seek(info.header_offset)
    header = f.read(30)
    f.read(int.from_bytes(header[26:28], "little") + int.from_bytes(header[28:30], "little"))
    buf = f.read(info.compress_size)
    if info.compress_type == 8:
        import zlib

        buf = zlib.decompress(buf, -15)
    if zipfile.crc32(buf) != info.CRC:
        raise ValueError("Damaged file")
    dest.write_bytes(buf)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rng = random.Random(42)
    jobs = []
    with (
        zipfile.ZipFile(RangeFile(URL, SIZE)) as z,
        (OUT / "protocol.csv").open("w", newline="") as dest,
    ):
        writer = csv.writer(dest)
        writer.writerow(["path", "speaker", "attack", "label", "split"])
        files = {Path(s).name: s for s in z.namelist()}
        print([s for s in files if ".cm." in s], flush=True)
        for part, split, n in [("train", "train", 64), ("dev", "val", 24), ("eval", "test", 32)]:
            (key,) = [
                s
                for s in files
                if f".cm.{part}." in s and s.endswith(".txt") and not s.startswith(".")
            ]
            protocol = z.read(files[key]).decode().strip().splitlines()
            for fake, truth in enumerate(["bonafide", "spoof"]):
                for line in rng.sample([s for s in protocol if s.strip().endswith(truth)], n):
                    spk, name, _, attack, label = line.split()
                    if not re.fullmatch("LA_[TDE]_[0-9]+", name) or label != truth:
                        raise ValueError(line)
                    jobs.append(z.getinfo(files[name + ".flac"]))
                    writer.writerow([(OUT / (name + ".flac")).as_posix(), spk, attack, fake, split])
    with ThreadPoolExecutor(4) as pool:
        for i, _ in enumerate(pool.map(fetch, jobs)):
            if i % 10 == 0:
                print(i + 1, "of", len(jobs), flush=True)


if __name__ == "__main__":
    main()
