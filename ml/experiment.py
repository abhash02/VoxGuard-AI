"""Supervised training, validation-only selection, locked testing and local inference."""

import argparse
import hashlib
import json
import os
import random
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .audio import activity, decode, windows
from .data import audit, check, load
from .evaluation import apply_calibration, calibrate, evaluate, select_threshold, slices
from .features import features

BASE = ["forest", "svm", "logistic"]
MODELS = BASE + ["cnn", "transformer"]


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False, default=float), encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def feature_array(x):
    return list(features(x).values())


def clips(path):
    x = decode(path)[0]
    return [w for _, w in windows(x, activity(x)[0])]


def extract_features(rows, folder):
    target = folder / "features.csv"
    import csv

    with target.open("w", newline="") as f:
        writer = csv.writer(f)
        for i, r in enumerate(rows.itertuples()):
            parts = clips(r.path)
            values = features(parts[len(parts) // 2])
            if i == 0:
                writer.writerow(["label", *values])
            writer.writerow([r.label, *values.values()])
            if i % 100 == 0:
                print("Extracted", i + 1, "of", len(rows), flush=True)


def fit_baselines(rows, folder, cfg):
    if not (folder / "features.csv").exists():
        extract_features(rows, folder)
    df = pd.read_csv(folder / "features.csv")
    if df.label.tolist() != rows.label.tolist():
        raise ValueError("Stale training features")
    X = df.drop(columns="label")
    opts = dict(class_weight="balanced", random_state=cfg["seed"])
    for name, clf in zip(
        BASE,
        [
            RandomForestClassifier(n_estimators=250, n_jobs=2, **opts),
            make_pipeline(StandardScaler(), SVC(**opts)),
            make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, **opts)),
        ],
        strict=False,
    ):
        print("Training", name, len(X), flush=True)
        clf.fit(X.to_numpy(), df.label)
        joblib.dump(clf, folder / (name + ".joblib"))
        if name == "forest":
            pd.Series(clf.feature_importances_, index=X.columns).sort_values(
                ascending=False
            ).to_csv(folder / "importance.csv")


def predictor(name, folder):
    if name in BASE:
        clf = joblib.load(folder / (name + ".joblib"))
        if name == "svm":
            return lambda x: float(clf.decision_function([feature_array(x)])[0])
        return lambda x: float(clf.predict_proba([feature_array(x)])[0, 1])
    if name not in MODELS:
        raise ValueError("Unknown classifier")
    import torch

    from .neural import logits, network, transform

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = network(name, folder).to(device).eval()

    @torch.inference_mode()
    def predict(x):
        return float(logits(model, transform(x, name)[None].to(device), name).sigmoid().item())

    return predict


def deployment(name, folder=None):
    folder = folder or Path(os.getenv("VOX_RUN", "reports/experiment"))
    spec = read(folder / "selection.json")
    meta = spec["models"][name]
    members = []
    for key, weight in meta.get("weights", {name: 1}).items():
        if weight > 0:
            members.append((weight, predictor(key, folder), spec["models"][key]["curve"]))

    def predict(wave):
        return sum(w * apply_calibration(f(wave), c) for w, f, c in members)

    return predict, meta["threshold"], meta["margin"], spec["version"]


def fit_weights(y, columns):
    x = np.column_stack(columns)
    k = x.shape[1]
    result = minimize(
        lambda w: log_loss(y, np.clip(x @ w, 1e-7, 1 - 1e-7)),
        np.ones(k) / k,
        bounds=[(0, 1)] * k,
        method="SLSQP",
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
    )
    if not result.success:
        raise ValueError(result.message)
    return result.x / result.x.sum()


def select(rows, names, folder, cfg, spec):
    scores = {}
    targets = rows.label.to_numpy()
    for name in names:
        predict = predictor(name, folder)
        raw = [[predict(w) for w in clips(r.path)] for r in rows.itertuples()]
        # Window labels inherit the file label. Partial spoofs need window annotations.
        coeff = calibrate(np.repeat(targets, list(map(len, raw))), np.concatenate(raw))
        scores[name] = np.array([apply_calibration(z, coeff).mean() for z in raw])
        spec["models"][name] = {"curve": coeff}
        del predict
    if len(names) > 1:
        weights = fit_weights(targets, list(scores.values()))
        scores["ensemble"] = np.column_stack(list(scores.values())) @ weights
        spec["models"]["ensemble"] = {"weights": dict(zip(names, weights.tolist(), strict=False))}
    for name, values in scores.items():
        t = select_threshold(targets, values)
        margin = min(cfg["margin"], t * 0.8, (1 - t) * 0.8)
        metric = evaluate(targets, values, t, margin)
        spec["models"][name].update(threshold=t, margin=margin, validation=metric["values"])
        print(name, "validation", metric["values"])
    pd.DataFrame({"label": targets, **scores}).to_csv(folder / "validation.csv", index=False)
    save(folder / "selection.json", spec)


def evaluate_run(rows, train, folder, output, external=False):
    usable = rows[rows.usable].copy()
    if usable.empty:
        raise ValueError("No usable evaluation audio")
    known = set(train.generator)
    usable["generator_status"] = [
        "human"
        if not r.label
        else "unknown"
        if r.generator.lower() in ["unknown", "-", "n/a"]
        else "seen"
        if r.generator in known
        else "unseen"
        for r in usable.itertuples()
    ]
    usable["speaker_status"] = "unseen"
    usable["length"] = pd.cut(
        usable.duration.astype(float), [0, 3, 15, np.inf], labels=["short", "medium", "long"]
    ).astype(str)
    scores = {}
    comparison = []
    for name in read(folder / "selection.json")["models"]:
        predict, t, margin, version = deployment(name, folder)
        usable["score"] = [np.mean([predict(w) for w in clips(path)]) for path in usable.path]
        scores[name] = usable.score.tolist()
        result = evaluate(usable.label, usable.score, t, margin)
        title = ("Cross-dataset" if external else "Held-out test") + " · " + name
        result.update(
            title=title,
            model=name + " " + version,
            groups=slices(usable, t, margin),
            note=f"{', '.join(sorted(set(rows.dataset)))} · {len(rows) - len(usable)} excluded by quality checks. Window calibration and threshold fitted on validation data.",
        )
        dest = output / (folder.name + ("-external-" if external else "-test-") + name)
        dest.mkdir(exist_ok=True, parents=True)
        save(dest / "metrics.json", result)
        comparison.append({"model": name, **result["values"]})
        print(title, result["values"])
        del predict
    prefix = "external" if external else "test"
    pd.DataFrame({"path": usable.path, "label": usable.label, **scores}).to_csv(
        folder / (prefix + "_scores.csv"), index=False
    )
    pd.DataFrame(comparison).to_csv(folder / (prefix + "_comparison.csv"), index=False)


def run(args):
    cfg = read(Path(args.config))
    import torch

    torch.set_num_threads(4)
    seed = cfg["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    folder = Path(cfg["run"])
    folder.mkdir(exist_ok=True, parents=True)
    df = load(cfg["manifest"])
    if "pcm_hash" not in df or "usable" not in df:
        raise ValueError("Run python -m ml.data first")
    check(df, cfg["strict_generators"])
    df.usable = df.usable.eq("True")
    check(df[df.usable], cfg["strict_generators"])
    stamp = hashlib.sha256(
        Path(cfg["manifest"]).read_bytes() + json.dumps(cfg, sort_keys=True).encode()
    ).hexdigest()
    if (folder / "run.json").exists() and read(folder / "run.json")["stamp"] != stamp:
        raise ValueError("Configuration changed. Choose a fresh run folder")
    save(folder / "run.json", dict(stamp=stamp, config=cfg))
    train, val, test = [df[(df.split == s) & df.usable] for s in ["train", "val", "test"]]
    action = args.action
    if (
        action in ("features", "baseline", "cnn", "transformer")
        and (folder / "selection.json").exists()
    ):
        raise ValueError("Locked run. Train in a new folder.")
    if action == "features":
        extract_features(train, folder)
    elif action == "baseline":
        fit_baselines(train, folder, cfg)
    elif action in ("cnn", "transformer"):
        from .neural import train_neural

        train_neural(train, val, action, folder, cfg)
    elif action == "select":
        if (folder / "selection.json").exists():
            raise ValueError("Already selected")
        names = args.models.split(",")
        if not set(names) <= set(MODELS) or len(set(names)) != len(names):
            raise ValueError("Check --models")
        select(val, names, folder, cfg, dict(version=stamp[:10], models={}))
    elif action == "test":
        evaluate_run(df[df.split == "test"], df[df.split != "test"], folder, folder.parent)
    elif action == "external":
        extra = load(args.external)
        if set(extra.dataset) & set(df.dataset):
            raise ValueError("Dataset must be independent")
        extra["split"] = "test"
        joined = audit(pd.concat([df, extra], ignore_index=True), cfg["strict_generators"])
        for key in ("speaker", "source", "pcm_hash"):
            if set(joined[key].iloc[len(df) :]) & set(df[key]):
                raise ValueError("External overlap in " + key)
        evaluate_run(joined.iloc[len(df) :], df[df.split != "test"], folder, folder.parent, True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=["features", "baseline", "cnn", "transformer", "select", "test", "external"],
    )
    parser.add_argument("--config", default="ml/configs/default.json")
    parser.add_argument("--models", default="forest,svm,logistic,cnn")
    parser.add_argument("--external")
    run(parser.parse_args())
