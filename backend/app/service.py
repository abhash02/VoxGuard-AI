from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import numpy as np

from ml.audio import SR, activity, unpack, visual, windows
from ml.detector import POOR, UNKNOWN, decide, engine
from ml.runtime_memory import release_hosted_memory


def analyze(filename, data, explain=True):
    start = perf_counter()
    name = Path(filename.replace(chr(92), "/")).name
    ext = Path(name).suffix.lower()[1:]
    wave, rate, channels = unpack(data, ext)
    flags, quality = activity(wave)
    engine.load()
    segments = []
    sensitivity = None
    score = None
    prediction = POOR if quality["issues"] else UNKNOWN
    if not quality["issues"] and engine.predict:
        for i, chunk in windows(wave, flags):
            value = engine.score(chunk)
            release_hosted_memory()
            segments.append(
                dict(
                    start=round(i / SR, 4),
                    end=round((i + len(chunk)) / SR, 4),
                    score=value,
                    prediction=decide(value, engine.threshold, engine.margin),
                )
            )
        if segments:
            score = float(np.mean([s["score"] for s in segments]))
            if not engine.calibrated:
                score = round(score, 6)
            prediction = decide(score, engine.threshold, engine.margin)
            if explain:
                peak = max(segments, key=lambda s: s["score"])
                a, b = [round(peak[k] * SR) for k in ("start", "end")]
                sensitivity = dict(
                    start=peak["start"],
                    end=peak["end"],
                    changes=engine.explain(wave[a:b], peak["score"]),
                )
        else:
            quality["issues"].append("Speech too fragmented to score")
            prediction = POOR
    release_hosted_memory(collect=True)
    plots = visual(wave, flags)
    return dict(
        id=str(uuid4()),
        filename="".join(c for c in name if c.isprintable())[:240],
        size=len(data),
        rate=rate,
        channels=channels,
        duration=round(len(wave) / SR, 3),
        created=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        score=score,
        prediction=prediction,
        quality=quality,
        segments=segments,
        visual=plots,
        model=engine.status(),
        elapsed=round(perf_counter() - start, 3),
        sensitivity=sensitivity,
    )
