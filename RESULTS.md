# PlantPulse — Results

All numbers come from scripts in this repo. Raw outputs: `eval/outputs/metrics.json` (training and evaluation) and `eval/outputs/latency.json`.

## Data and split

UCI AI4I 2020 Predictive Maintenance dataset: 10,000 rows, 339 machine failures (3.4%). Stratified 80/20 split with seed 42: 8,000 training rows (271 failures) and 2,000 unseen test rows (68 failures). Command: `python -m scripts.train`.

## Failure vs no failure (test set, 2,000 unseen rows)

Model choice used 5-fold cross-validation PR-AUC on the training rows only. The threshold was tuned on out-of-fold training predictions (maximising F2, recall counted four times as much as precision). The test set was used once, for the numbers below.

| Model | Threshold | Precision | Recall | F1 | PR-AUC | Missed failures | False alarms |
|---|---|---|---|---|---|---|---|
| Logistic Regression (balanced) | 0.5 | 0.178 | 0.882 | 0.296 | 0.434 | 8 | 277 |
| Logistic Regression (balanced) | 0.813 (tuned) | 0.375 | 0.574 | 0.453 | 0.434 | 29 | 65 |
| Random Forest (balanced) | 0.5 | 0.903 | 0.824 | 0.862 | 0.882 | 12 | 6 |
| **Random Forest (balanced), chosen** | **0.451 (tuned)** | **0.892** | **0.853** | **0.872** | **0.882** | **10** | **7** |

Chosen model: Random Forest, ROC-AUC 0.982. Confusion matrix at the chosen threshold: 1,925 true negatives, 7 false alarms, 10 missed failures, 58 caught failures.

**Why not accuracy.** A model that predicts "no failure" for every row is 96.6% accurate on the test set and catches nothing. That is why the app reports precision, recall, F1 and PR-AUC.

**Honest notes.**
- Logistic Regression is a weak fit: the failure rules are non-linear (bands and products of sensors). Its tuned threshold also generalised worse than 0.5 on the test set (recall 0.574 vs 0.882), a reminder that a threshold tuned on out-of-fold data is still an estimate. 68 test failures is a small sample, so the Random Forest numbers carry a margin of a few points.
- The dataset is synthetic. Its failure labels follow engineering rules plus some randomness, so these scores show the method works, not that a real plant would see them.

## Failure type (Random Forest, one output per mode)

| Mode | Test cases | PR-AUC | Recall at 0.3 | Precision at 0.3 |
|---|---|---|---|---|
| HDF heat dissipation | 29 | 0.957 | 1.00 | 0.91 |
| PWF power | 13 | 1.000 | 1.00 | 1.00 |
| OSF overstrain | 16 | 1.000 | 1.00 | 0.73 |
| TWF tool wear | 10 | 0.072 | 0.40 | 0.05 |

The top guess names a real failure mode for 98.5% of the 66 test failures that have a labelled mode. **Tool wear failures are close to unpredictable** (PR-AUC 0.072): in this dataset a tool fails at a random point between 200 and 240 minutes of wear, so sensors only show that the window has begun. Random failures (RNF) are excluded for the same reason.

## What the model relies on (permutation importance, drop in PR-AUC)

Rotational speed 0.393, temperature difference 0.264, strain 0.156, power 0.088, torque 0.050. Three of the top four are features I engineered, which is why engineering them mattered.

## Engineering checks

| Check | Result |
|---|---|
| `pytest` | 24 tests pass and 7 browser tests are skipped without `E2E_BASE_URL` (features, predictor, priorities, API, rate limit, pages) on SQLite |
| `ruff check` | clean |
| Scoring latency (local, one thread) | single reading median 24.9 ms; with explanation 37.9 ms; batch of 10 machines 26.0 ms (`python -m scripts.latency`) |
| Model file | 2.1 MB |
| Memory (local, all pages opened, replay running) | 261 MB peak, under Render's 512 MB |
| Live URL | `/health`, every page, `/docs` and the API verified with curl on Render |

## Demo data

The plant is simulated: 10 machines (5 L, 3 M, 2 H) receive unseen test rows every 6 seconds. One tick in ten draws a real failure row so the floor is not always green. The downtime hours and rupee costs on the Priorities page are stated assumptions, not data.
