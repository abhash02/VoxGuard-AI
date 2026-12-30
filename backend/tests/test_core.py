import io

import numpy as np
import pandas as pd
import pytest
import soundfile as sf

from ml import audio
from ml.data import check, partition
from ml.detector import FAKE, REAL, UNKNOWN, Detector, decide
from ml.evaluation import apply_calibration, calibrate, evaluate, select_threshold
from ml.experiment import fit_weights
from ml.features import features, mel


def test_decisions():
    assert decide(None) == decide(0.5) == UNKNOWN
    assert decide(0.1) == REAL and decide(0.8) == FAKE
    assert decide(0.75, 0.7, 0.1) == UNKNOWN


def test_loader_failure_and_cache(monkeypatch):
    model = Detector()
    calls = []

    def fail():
        calls.append(1)
        raise FileNotFoundError

    monkeypatch.setattr(model, "_pretrained", fail)
    assert not model.load().status()["available"]
    assert model.load().score(np.zeros(4000)) is None and calls == [1]


def test_numbers():
    y = [0, 0, 1, 1]
    raw = [0.1, 0.2, 0.8, 0.9]
    scores = apply_calibration(raw, calibrate(y, raw))
    t = select_threshold(y, scores)
    assert scores[1] < t <= scores[2]
    assert evaluate(y, scores, t)["matrix"] == [[2, 0], [0, 2]]
    result = evaluate(y, [0.1, 0.6, 0.3, 0.9])
    assert result["values"]["FNR"] == 0.5 and result["values"]["FPR"] == 0.5
    assert result["values"]["Coverage"] == 0.75
    assert np.isclose(result["values"]["EER"], 0.5)
    assert fit_weights(y, [raw, raw[::-1]])[0] > 0.99
    with pytest.raises(ValueError):
        calibrate(y, raw[::-1])


def test_silence_and_clipping():
    for wave in (np.zeros(32000), np.ones(16000)):
        flags, quality = audio.activity(wave)
        assert quality["issues"]


def test_segments():
    wave = np.zeros(9 * 16000)
    spans = list(audio.windows(wave, np.ones(300, dtype=bool)))
    assert [i for i, _ in spans] == [0, 32000, 64000, 80000]
    assert not list(audio.windows(wave, np.zeros(300, dtype=bool)))


def test_feature_shapes():
    x = np.sin(2 * np.pi * 200 * np.arange(32000) / 16000).astype("float32")
    f = features(x)
    assert abs(f["pitch_mean"] - 200) < 3
    # 60 cepstral rows, 7 contrast bands, six spectral/time rows, three pitch aggregates.
    assert len(f) == 2 * (60 + 7 + 6) + 3 and np.isfinite(list(f.values())).all()
    assert mel(x).shape == (64, 400)


def test_neural():
    import torch

    from ml.neural import MelCNN, transform

    assert MelCNN().eval()(torch.zeros(2, 1, 64, 400)).shape == (2,)
    assert transform(np.ones(20000), "transformer").shape == (64000,)


@pytest.mark.parametrize("ext", audio.FORMATS)
def test_formats(ext, tmp_path):
    src = tmp_path / "in.wav"
    sf.write(src, np.zeros((22050, 2)), 22050)
    path = tmp_path / ("sample." + ext)
    audio.command(["ffmpeg", "-v", "error", "-i", str(src), str(path)])
    x, rate, channels = audio.unpack(path.read_bytes(), ext)
    assert abs(len(x) - 16000) < 2000 and channels == 2 and rate >= 16000


def test_duration(monkeypatch):
    monkeypatch.setattr(audio, "LIMIT", 1)
    buf = io.BytesIO()
    sf.write(buf, np.zeros(48000), 16000, format="WAV")
    with pytest.raises(audio.InvalidAudio, match="exceeds"):
        audio.unpack(buf.getvalue(), "wav")


def test_isolation():
    df = pd.DataFrame(
        [
            dict(
                path=str(i),
                label=i % 2,
                speaker=str(i // 2),
                source=str(i // 2),
                generator="g" + str(i // 2),
                pcm_hash=str(i),
            )
            for i in range(48)
        ]
    )
    df = partition(df, True)
    for col in ["source", "speaker", "pcm_hash", "generator"]:
        other = df.copy()
        other.loc[other.label == 1, col] = "linked"
        with pytest.raises(ValueError):
            check(other, True)
