"""Local single-file analysis, without history or metadata persistence."""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
from backend.app.report import report
from backend.app.service import analyze
from ml.audio import MAX_BYTES

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file", type=Path)
    p.add_argument("--pdf", type=Path)
    args = p.parse_args()
    if args.file.stat().st_size > MAX_BYTES:
        p.error("File exceeds configured limit")
    result = analyze(args.file.name, args.file.read_bytes())
    if args.pdf:
        with args.pdf.open("xb") as output:
            output.write(report(result))
    result.pop("visual")
    print(json.dumps(result, indent=2))
