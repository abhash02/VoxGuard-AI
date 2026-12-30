import base64
import io
from pathlib import Path

import numpy as np
import pymupdf
import pytest
import soundfile as sf
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend.app import main
from ml.detector import REAL
from scripts.download_model import MODEL


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "history.db"
    previous = main.db
    main.db = create_engine("sqlite:///" + str(path))
    with TestClient(main.app) as c:
        yield c
    main.db = previous


def silence(n=32000):
    buf = io.BytesIO()
    sf.write(buf, np.zeros(n), 16000, format="WAV")
    return buf.getvalue()


def test_docs(client):
    for path in ["health", "history", "statistics", "models", "model/status", "metrics"]:
        assert client.get("/api/" + path).is_success
    assert "/api/analyze" in client.get("/openapi.json").json()["paths"]


def test_invalid(client):
    for name, b in [
        ("a.wav", b"bad"),
        ("x.exe", silence()),
        ("x.flac", silence()),
        ("a.wav", silence(300)),
    ]:
        assert client.post("/api/analyze", files={"file": (name, b)}).status_code == 422
    assert (
        client.post("/api/analyze", headers={"Origin": "https://example.invalid"}).status_code
        == 403
    )
    assert client.post("/api/analyze", headers={"Content-Length": "500000000"}).status_code == 413
    assert client.get("/api/history/nope").status_code == 404


def test_history_and_report(client):
    client.delete("/api/history?confirm=true")
    d = client.post("/api/analyze", files={"file": ("../../=unsafe.wav", silence())}).json()
    assert d["filename"] == "=unsafe.wav" and d["score"] is None
    assert d["prediction"] == "Insufficient Audio Quality"
    assert client.get("/api/statistics").json()["total"] == 1
    assert "'=unsafe.wav" in client.get("/api/export/csv").text
    assert client.get("/api/history/" + d["id"]).json()["quality"]["speech"] == 0
    pdf = client.get("/api/report/" + d["id"]).content
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        assert d["id"] in doc[0].get_text() and doc[0].get_images()
    assert client.delete("/api/history").status_code == 400
    assert client.delete("/api/history/" + d["id"]).json()["deleted"] == 1


def test_private_and_rollback(client):
    files = {"file": ("short.wav", silence(8000)), "other": ("bad.wav", b"bad")}
    initial = len(client.get("/api/history").json())
    assert client.post("/api/compare", files=files).status_code == 422
    files["other"] = files["file"]
    result = client.post("/api/compare?save=false", files=files).json()
    assert len(result) == 2 and base64.b64decode(result[0]["pdf"]).startswith(b"%PDF")
    assert len(client.get("/api/history").json()) == initial


@pytest.mark.skipif(not (MODEL / "model.safetensors").exists(), reason="Download weights first")
def test_loaded(client):
    assert client.get("/api/model/status").json()["available"]


@pytest.mark.skipif(
    not Path("datasets/pilot/5785.wav").exists(), reason="Run optional pilot download"
)
def test_real_inference(client):
    data = Path("datasets/pilot/5785.wav").read_bytes()
    kwargs = {"files": {"file": ("synthetic.wav", data)}}
    first = client.post("/api/analyze?save=false", **kwargs).json()
    assert first["prediction"] == REAL and first["score"] < 0.35
    assert len(first["sensitivity"]["changes"]) == 4
    kwargs["files"]["file"] = ("real.wav", data)
    assert (
        client.post("/api/analyze?save=false&explain=false", **kwargs).json()["score"]
        == first["score"]
    )


def test_long_file_and_paginated_report(client):
    # Exercise the real maximum duration with silence and an isolated pagination fixture.
    from backend.app.report import report

    data = silence(16000 * 300)
    r = client.post("/api/analyze?save=false", files={"file": ("five.wav", data)}).json()
    assert r["duration"] == 300 and r["score"] is None
    r["segments"] = [
        {"start": i, "end": i + 4, "score": 0.5, "prediction": "Uncertain Result"}
        for i in range(0, 298, 2)
    ]
    with pymupdf.open(stream=report(r), filetype="pdf") as doc:
        assert len(doc) > 1
        assert "296.00 - 300.00 s" in doc[-1].get_text()
        assert all(r["id"] in page.get_text() for page in doc)
        for page in doc:
            for x0, y0, x1, y1, *_ in page.get_text("blocks"):
                assert 0 <= x0 < x1 <= page.rect.width
                assert 0 <= y0 < y1 <= page.rect.height
