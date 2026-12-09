"""Loads the trained models once and turns a sensor reading into risk, failure type and reasons."""

import json
import threading
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from app.core.config import get_settings
from app.ml.features import MODE_HINTS, MODE_NAMES, MODES, SENSOR_LABELS, SENSORS, add_features

ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / "artifacts" / "model.joblib"
METRICS_PATH = ROOT / "eval" / "outputs" / "metrics.json"


@dataclass
class Prediction:
    risk: float
    status: str  # ok / watch / critical
    top_mode: str | None
    mode_probs: dict[str, float]
    reasons: list[dict] = field(default_factory=list)

    @property
    def mode_name(self) -> str | None:
        return MODE_NAMES.get(self.top_mode) if self.top_mode else None

    @property
    def hint(self) -> str | None:
        return MODE_HINTS.get(self.top_mode) if self.top_mode else None


class Predictor:
    def __init__(self, path: Path = MODEL_PATH) -> None:
        bundle = joblib.load(path)
        self.binary = bundle["binary"]
        self.types = bundle["types"]
        self.threshold: float = bundle["threshold"]
        self.medians: dict[str, float] = bundle["medians"]
        self.model_name: str = bundle["name"]
        for est in (self.binary, self.types):  # one thread: the app serves small requests, threads only add overhead
            if hasattr(est, "n_jobs"):
                est.n_jobs = 1
        self._lock = threading.Lock()

    def status_for(self, risk: float) -> str:
        if risk >= self.threshold:
            return "critical"
        if risk >= self.threshold * get_settings().amber_ratio:
            return "watch"
        return "ok"

    def _frame(self, rows: list[dict]) -> pd.DataFrame:
        return add_features(pd.DataFrame(rows))

    def predict_many(self, rows: list[dict]) -> list[Prediction]:
        if not rows:
            return []
        X = self._frame(rows)
        with self._lock:
            risk = self.binary.predict_proba(X)[:, 1]
            per_mode = np.column_stack(
                [p[:, 1] if p.shape[1] > 1 else np.zeros(len(X)) for p in self.types.predict_proba(X)]
            )
        out = []
        for r, pm in zip(risk, per_mode, strict=True):
            risk_f = float(r)
            probs = {m: round(float(v), 3) for m, v in zip(MODES, pm, strict=True)}
            top = max(probs, key=probs.get) if risk_f >= self.threshold * get_settings().amber_ratio else None
            out.append(Prediction(round(risk_f, 4), self.status_for(risk_f), top, probs))
        return out

    def predict(self, row: dict, explain: bool = False) -> Prediction:
        pred = self.predict_many([row])[0]
        if explain:
            pred.reasons = self.explain(row, pred.risk)
        return pred

    def explain(self, row: dict, base_risk: float | None = None, top: int = 3) -> list[dict]:
        """Occlusion: set one sensor at a time to its typical (median) value and see how much the risk falls.

        Positive = this reading pushes the risk up. Engineered features are recomputed, so power, strain and the
        temperature gap respond to the change as well.
        """
        base = base_risk if base_risk is not None else self.predict_many([row])[0].risk
        variants = []
        for s in SENSORS:
            v = dict(row)
            v[s] = self.medians[s]
            variants.append(v)
        X = self._frame(variants)
        with self._lock:
            alt = self.binary.predict_proba(X)[:, 1]
        items = [
            {"sensor": s, "label": SENSOR_LABELS[s], "value": row[s], "effect": round(float(base - a), 4)}
            for s, a in zip(SENSORS, alt, strict=True)
        ]
        items.sort(key=lambda d: -abs(d["effect"]))
        return items[:top]


@lru_cache
def get_predictor() -> Predictor:
    return Predictor()


def load_metrics() -> dict:
    try:
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
