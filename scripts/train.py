"""Train and evaluate the failure models. Writes artifacts/model.joblib, eval/outputs/metrics.json, eval/replay.csv.

Run: python -m scripts.train
Selection uses cross-validation on the training split only; the test split is touched once at the end.
"""

import json
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.features import FEATURES, MODES, add_features, load_raw

SEED = 42
OUT = Path("eval/outputs")
OUT.mkdir(parents=True, exist_ok=True)
Path("artifacts").mkdir(exist_ok=True)


def f2(p: float, r: float) -> float:
    return 0.0 if p + r == 0 else 5 * p * r / (4 * p + r)


def pick_threshold(y: np.ndarray, proba: np.ndarray) -> tuple[float, dict]:
    """Threshold that maximises F2 (recall counts 4x precision) on out-of-fold training predictions."""
    p, r, t = precision_recall_curve(y, proba)
    scores = [f2(pi, ri) for pi, ri in zip(p[:-1], r[:-1], strict=True)]
    i = int(np.argmax(scores))
    return float(t[i]), {
        "oof_precision": round(float(p[i]), 3),
        "oof_recall": round(float(r[i]), 3),
        "oof_f2": round(scores[i], 3),
    }


def metrics_at(y: np.ndarray, proba: np.ndarray, thr: float) -> dict:
    pred = (proba >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {
        "threshold": round(thr, 3),
        "precision": round(precision_score(y, pred, zero_division=0), 3),
        "recall": round(recall_score(y, pred), 3),
        "f1": round(f1_score(y, pred), 3),
        "accuracy": round(float((pred == y).mean()), 4),
        "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def main() -> None:
    t0 = time.time()
    raw = load_raw("data/raw/ai4i2020.csv")
    X = add_features(raw)
    y = raw["failure"].to_numpy()
    Ym = raw[MODES].to_numpy()
    idx = np.arange(len(raw))
    tr, te = train_test_split(idx, test_size=0.2, stratify=y, random_state=SEED)
    Xtr, Xte, ytr, yte = X.iloc[tr], X.iloc[te], y[tr], y[te]
    print(f"train {len(tr)} ({ytr.sum()} failures), test {len(te)} ({yte.sum()} failures)")

    candidates = {
        "Logistic Regression": make_pipeline(
            StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000, random_state=SEED)
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=12,
            min_samples_leaf=3,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=SEED,
        ),
    }
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    report: dict = {
        "seed": SEED,
        "n_train": len(tr),
        "n_test": len(te),
        "test_failures": int(yte.sum()),
        "test_failure_rate_pct": round(100 * float(yte.mean()), 2),
        "models": {},
    }
    fitted, oof = {}, {}
    for name, est in candidates.items():
        oof[name] = cross_val_predict(est, Xtr, ytr, cv=cv, method="predict_proba")[:, 1]
        cv_ap = average_precision_score(ytr, oof[name])
        est.fit(Xtr, ytr)
        fitted[name] = est
        proba = est.predict_proba(Xte)[:, 1]
        thr, thr_info = pick_threshold(ytr, oof[name])
        p, r, t = precision_recall_curve(yte, proba)
        report["models"][name] = {
            "cv_pr_auc": round(float(cv_ap), 3),
            "test_pr_auc": round(float(average_precision_score(yte, proba)), 3),
            "test_roc_auc": round(float(roc_auc_score(yte, proba)), 3),
            "at_0.5": metrics_at(yte, proba, 0.5),
            "at_tuned": {**metrics_at(yte, proba, thr), **thr_info},
            "pr_curve": {
                "precision": [round(float(x), 4) for x in p[::4]],
                "recall": [round(float(x), 4) for x in r[::4]],
            },
        }
        print(name, "CV PR-AUC", round(cv_ap, 3), "test PR-AUC", report["models"][name]["test_pr_auc"])
    report["naive_all_healthy_accuracy"] = round(1 - float(yte.mean()), 4)

    best = max(report["models"], key=lambda n: report["models"][n]["cv_pr_auc"])
    report["chosen_model"] = best
    report["chosen_threshold"] = report["models"][best]["at_tuned"]["threshold"]
    print("chosen by CV PR-AUC:", best, "threshold", report["chosen_threshold"])

    # Failure-type model: one forest, one output per mode (a machine can show more than one mode at once).
    type_model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=SEED,
    ).fit(Xtr, Ym[tr])
    probs = np.column_stack([p[:, 1] if p.shape[1] > 1 else np.zeros(len(Xte)) for p in type_model.predict_proba(Xte)])
    report["type_model"] = {}
    for j, m in enumerate(MODES):
        yt = Ym[te][:, j]
        report["type_model"][m] = {
            "test_positives": int(yt.sum()),
            "pr_auc": round(float(average_precision_score(yt, probs[:, j])), 3),
            "recall_at_0.3": round(float(recall_score(yt, probs[:, j] >= 0.3)), 3),
            "precision_at_0.3": round(float(precision_score(yt, probs[:, j] >= 0.3, zero_division=0)), 3),
        }
    fail_te = np.where(yte == 1)[0]
    has_mode = fail_te[Ym[te][fail_te].sum(axis=1) > 0]
    top = probs[has_mode].argmax(axis=1)
    hit = [Ym[te][i, k] == 1 for i, k in zip(has_mode, top, strict=True)]
    report["type_top1_accuracy_on_test_failures"] = round(float(np.mean(hit)), 3)
    report["type_top1_n"] = int(len(has_mode))

    # Global importance on the chosen model (test set, permutation, PR-AUC drop).
    pi = permutation_importance(
        fitted[best], Xte, yte, scoring="average_precision", n_repeats=5, random_state=SEED, n_jobs=-1
    )
    report["permutation_importance"] = sorted(
        [
            {"feature": f, "drop_in_pr_auc": round(float(v), 4)}
            for f, v in zip(FEATURES, pi.importances_mean, strict=True)
        ],
        key=lambda d: -d["drop_in_pr_auc"],
    )
    report["feature_medians"] = {f: round(float(v), 3) for f, v in Xtr.median().items()}

    joblib.dump(
        {
            "binary": fitted[best],
            "types": type_model,
            "threshold": report["chosen_threshold"],
            "medians": Xtr.median().to_dict(),
            "name": best,
        },
        "artifacts/model.joblib",
        compress=3,
    )
    # Held-out rows for the live replay (never seen in training).
    rep = raw.iloc[te][
        ["product_id", "type", "air_temp_k", "process_temp_k", "rpm", "torque_nm", "tool_wear_min", "failure", *MODES]
    ]
    rep.to_csv("eval/replay.csv", index=False)
    report["trained_at"] = time.strftime("%Y-%m-%d %H:%M")
    report["train_seconds"] = round(time.time() - t0, 1)
    (OUT / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    m = report["models"][best]["at_tuned"]
    print(f"TEST {best}: P={m['precision']} R={m['recall']} F1={m['f1']} conf={m['confusion']}")
    print("types", report["type_top1_accuracy_on_test_failures"], "n", report["type_top1_n"])


if __name__ == "__main__":
    main()
