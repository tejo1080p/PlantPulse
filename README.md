# PlantPulse — Predictive Maintenance Dashboard

An unplanned breakdown stops a production line. PlantPulse scores a plant of machines from their sensor readings, shows which are likely to fail, the likely failure type and the reasons, raises alerts that a supervisor can acknowledge or resolve, and ranks maintenance by risk times downtime cost.

**Live demo:** https://plantpulse-kckc.onrender.com (free tier: the first load after idle takes about a minute) · **API docs:** `/docs`

![Plant floor](docs/screenshots/floor-desktop-light.png)
![Model page](docs/screenshots/model-desktop-light.png)

## Results

| Metric (2,000 unseen rows, 68 failures) | Value |
|---|---|
| Random Forest: recall / precision / F1 | **85.3% / 89.2% / 0.872** |
| Random Forest PR-AUC vs Logistic Regression | **0.88 vs 0.43** |
| Failures missed / false alarms | 10 / 7 |
| Failure type named correctly (66 failures with a labelled mode) | 98.5% |
| Scoring latency (single reading) | 25 ms |
| Tests | 23 passing |

Details, commands and caveats (synthetic data, tool wear failures are close to random) are in [RESULTS.md](RESULTS.md). Teaching guide: [GUIDE.md](GUIDE.md).

## Architecture

```mermaid
flowchart LR
  D[UCI AI4I 2020] --> T[scripts.train: features, LR vs RF, threshold]
  T --> A[artifacts/model.joblib]
  R[Replay of held-out rows] --> F[Fleet service]
  A --> F
  A --> W[What-if]
  F --> P[(Neon Postgres: machines, alerts)]
  P --> UI[NiceGUI: floor, alerts, priorities, model]
  W --> UI
  API[FastAPI /api/v1] --> F
```

## Features
- **Plant floor:** 10 machine tiles with risk, status, sparkline and likely failure; a live alert feed; click a tile for the reasons and the last readings.
- **What-if:** five sensor sliders and presets; risk gauge, likely failure and the readings that drive it.
- **Alerts:** stored in Postgres; acknowledge or resolve.
- **Priorities:** risk x expected downtime x cost per hour, with the formula and assumptions shown.
- **Model:** Logistic Regression vs Random Forest, confusion matrix, precision-recall curve, feature importance.

## Run locally
```bash
python -m venv .venv && .venv/Scripts/activate        # source .venv/bin/activate on macOS/Linux
pip install -r requirements-dev.txt
cp .env.example .env                                    # DATABASE_URL (Neon or sqlite:///./local.db)
alembic upgrade head
python -m scripts.train                                 # needs data/raw/ai4i2020.csv from the UCI repository
python -m app                                           # http://localhost:8000
pytest -q
```

## Honest limitations
- The dataset is synthetic; real sensor data is noisier and failure labels are less clean.
- 68 test failures is a small sample; the numbers have a margin of a few points.
- Tool wear failures are essentially random inside a wear window, so they are flagged by wear, not predicted.
- The downtime hours and rupee costs behind the priority list are assumptions to be replaced with plant data.
- The plant is simulated; readings are a replay of unseen dataset rows, not a live feed.
