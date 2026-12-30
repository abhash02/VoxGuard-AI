"""File-level metrics. Synthetic is the positive class throughout."""

import numpy as np
from sklearn import metrics as sk
from sklearn.calibration import calibration_curve
from sklearn.linear_model import LogisticRegression


def calibrate(y, raw):
    fit = LogisticRegression(C=10).fit(np.array(raw).reshape(-1, 1), y)
    if fit.coef_[0, 0] <= 0:
        raise ValueError("Validation scores do not rank the positive class above chance")
    return [float(fit.coef_[0, 0]), float(fit.intercept_[0])]


def apply_calibration(raw, coeff):
    return 1 / (1 + np.exp(-coeff[0] * np.asarray(raw) - coeff[1]))


def select_threshold(y, p):
    fpr, tpr, t = sk.roc_curve(y, p)
    index = 1 + np.argmax((tpr - fpr)[1:])
    return float(np.clip(t[index], 0.001, 0.999))


def points(x, y):
    idx = np.unique(np.linspace(0, len(x) - 1, min(200, len(x))).astype(int))
    return [{"x": round(float(x[i]), 5), "y": round(float(y[i]), 5)} for i in idx]


def evaluate(y, scores, t=0.5, margin=0.15):
    y, p = np.asarray(y), np.asarray(scores)
    pred = (p >= t).astype(int)
    kept = abs(p - t) >= margin
    matrix = sk.confusion_matrix(y, pred, labels=[0, 1])
    tn, fp, fn, tp = map(int, matrix.ravel())
    values = dict(
        Accuracy=sk.accuracy_score(y, pred),
        Precision=sk.precision_score(y, pred, zero_division=0),
        Recall=tp / (tp + fn) if tp + fn else None,
        F1=sk.f1_score(y, pred, zero_division=0),
        FPR=fp / (tn + fp) if tn + fp else None,
        FNR=fn / (fn + tp) if fn + tp else None,
        Coverage=float(kept.mean()),
        SelectiveAccuracy=sk.accuracy_score(y[kept], pred[kept]) if kept.any() else None,
    )
    curves = {}
    if len(np.unique(y)) == 2:
        x, r, _ = sk.roc_curve(y, p)
        pr, rc, _ = sk.precision_recall_curve(y, p)
        frac, mean = calibration_curve(y, p, n_bins=10)
        values.update(
            BalancedAccuracy=sk.balanced_accuracy_score(y, pred),
            ROC_AUC=sk.roc_auc_score(y, p),
            EER=float(np.interp(0, x + r - 1, x)),
        )
        curves = {
            "ROC": points(x, r),
            "Precision–recall": points(rc, pr),
            "Calibration": points(mean, frac),
        }
    return dict(
        n=len(y), threshold=t, margin=margin, values=values, matrix=matrix.tolist(), curves=curves
    )


def slices(frame, t, margin):
    result = {}
    for col in (
        "dataset",
        "language",
        "generator",
        "device",
        "condition",
        "length",
        "speaker_status",
        "generator_status",
    ):
        if col in frame:
            for name, rows in frame.groupby(col):
                r = evaluate(rows.label, rows.score, t, margin)
                result[f"{col} / {name}"] = {"n": r["n"], **r["values"]}
    return result
