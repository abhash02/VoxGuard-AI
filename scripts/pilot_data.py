"""Read a bounded, reproducible non-commercial evaluation subset of the official ZIP."""

import csv
import io
import random
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

REV = "848bdd3a2b6e254ff79ab774c867f202cc6a318f"
URL = (
    "https://huggingface.co/datasets/mueller91/In-The-Wild/resolve/"
    + REV
    + "/release_in_the_wild.zip"
)
SIZE = 8161489023


class RangeFile(io.RawIOBase):
    def __init__(self, url=URL, size=SIZE, blocksize=524288):
        self.url, self.size, self.blocksize = url, size, blocksize

    pos = 0
    start = 0
    block = b""

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        return self.pos

    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos + n)
        if end <= self.pos:
            return b""
        if not self.start <= self.pos <= end <= self.start + len(self.block):
            self.start = self.pos if self.pos < self.size - 4096 else self.size - 4096
            last = min(self.size, max(end, self.start + self.blocksize)) - 1
            if last - self.start > 32000000:
                raise ValueError("Unexpectedly large range")
            for attempt in range(3):
                try:
                    req = Request(
                        self.url + f"?download=true&offset={self.start}&try={attempt}",
                        headers={"Range": f"bytes={self.start}-{last}"},
                    )
                    with urlopen(req, timeout=50) as r:
                        if r.status != 206 or not r.headers["Content-Range"].startswith(
                            f"bytes {self.start}-"
                        ):
                            raise OSError("Range support required")
                        self.block = r.read(last - self.start + 1)
                    break
                except OSError:
                    if attempt == 2:
                        raise
        data = self.block[self.pos - self.start : end - self.start]
        self.pos = end
        return data


def main():
    out = Path("datasets/pilot")
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(RangeFile()) as z:
        meta = next(n for n in z.namelist() if n.endswith("/meta.csv") or n == "meta.csv")
        rows = list(
            csv.DictReader(io.StringIO(z.read(meta).decode("utf-8-sig")), skipinitialspace=True)
        )
        print(len(rows), rows[0].keys(), set(r["label"] for r in rows), flush=True)
        rng = random.Random(42)
        selected = []
        for label in ["bona-fide", "spoof"]:
            selected.extend(rng.sample([r for r in rows if r["label"].strip() == label], 16))
        for row in selected:
            name = Path(row["file"]).name
            dest = out / name
            if not dest.exists():
                dest.write_bytes(z.read(meta[:-8] + name))
            print(name, flush=True)
        with (out / "meta.csv").open("w", newline="", encoding="utf8") as f:
            writer = csv.DictWriter(f, fieldnames=selected[0].keys())
            writer.writeheader()
            writer.writerows(selected)


if __name__ == "__main__":
    main()
