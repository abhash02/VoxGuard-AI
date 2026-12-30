import ast
import json
from pathlib import Path

import numpy as np
import pytest


def test_notebooks():
    paths = list(Path("notebooks").glob("*.ipynb"))
    assert len(paths) == 8
    for path in paths:
        book = json.loads(path.read_text(encoding="utf-8"))
        assert book["nbformat"] == 4
        for cell in book["cells"]:
            if cell["cell_type"] == "code":
                ast.parse("".join(cell["source"]))


@pytest.mark.skipif(
    not Path("reports/asv-sample/selection.json").exists(), reason="Requires completed LA sample"
)
@pytest.mark.parametrize("name", ["logistic", "svm", "forest", "cnn", "ensemble"])
def test_deployment(name):
    import pandas as pd

    from ml.experiment import clips, deployment

    folder = Path("reports/asv-sample")
    row = pd.read_csv(folder / "test_scores.csv").iloc[0]
    if not Path(row.path).exists():
        pytest.skip("Raw LA sample not installed")
    model, t, margin, _ = deployment(name, folder)
    assert 0 < margin < t < 1
    assert np.isclose(np.mean([model(w) for w in clips(row.path)]), row[name], atol=1e-5)


def test_saved_metrics():
    for path in Path("reports").glob("*/metrics.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert np.sum(data["matrix"]) == data["n"]
        assert np.isclose(data["values"]["Accuracy"], np.trace(data["matrix"]) / data["n"])
