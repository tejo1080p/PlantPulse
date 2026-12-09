"""Scoring latency of the loaded model (no network): single reading and the 10-machine replay batch."""

import json
import statistics
import time
from pathlib import Path

from app.services.predictor import get_predictor

ROW = {"type": "M", "air_temp_k": 300.0, "process_temp_k": 310.0, "rpm": 1500, "torque_nm": 40.0, "tool_wear_min": 100}
p = get_predictor()
p.predict(ROW)


def timed(fn, n=200):
    xs = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        xs.append((time.perf_counter() - t) * 1000)
    xs.sort()
    return {"median_ms": round(statistics.median(xs), 2), "p95_ms": round(xs[int(n * 0.95)], 2)}


out = {
    "single_prediction": timed(lambda: p.predict(ROW)),
    "single_with_explanation": timed(lambda: p.predict(ROW, explain=True), 100),
    "batch_of_10": timed(lambda: p.predict_many([ROW] * 10)),
    "model_file_mb": round(Path("artifacts/model.joblib").stat().st_size / 1e6, 2),
}
Path("eval/outputs/latency.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out))
