# PlantPulse — Guide (textbook + interview manual)

## 1. The problem in plain words
A machine in a factory wears out, overheats or gets overloaded. If it fails during production, the line stops, parts are scrapped and people scramble. If maintenance is done too early, you waste money and time. **Predictive maintenance** tries to say, from sensor readings, "this machine is likely to fail soon, probably in this way", so the team fixes the right machine at the right time. PlantPulse is a small, honest version of that: a dashboard backed by a model trained on a public dataset.

## 2. What the app does (screen by screen)
- **Plant floor:** 10 simulated machines as pastel tiles (ID, risk %, sparkline, status) grouped into three lanes by quality type (L, M, H). A header strip counts machines by status, and the filter hides tiles without rebuilding them. Click a tile for a drawer with the likely failure, "why" bars and the last readings of each sensor. A feed on the right shows live alerts with Acknowledge and Resolve.
- **Alerts:** three counts (open, acknowledged, resolved), all alerts stored in Postgres, filter active/resolved, row click opens details and actions.
- **Priorities:** which machine to fix first, ranked by `risk x expected downtime hours x cost per hour`, with assumptions visible.
- **What-if:** five sliders (air temperature, process temperature, speed, torque, tool wear) and a type selector; a gauge, the likely failure type and the readings that drive the risk.
- **Model:** the evidence: Logistic Regression vs Random Forest, confusion matrix, precision-recall curve, feature importance, failure-type results.

### Design choices
A calm Nordic style for a monitoring tool: problems should be clear but never shouty. Status is carried by soft pastel colour fields (green, amber, rose) instead of borders or alarm red, always with a word beside the colour so it does not depend on colour alone. The layout is a slim 56 px icon rail on the left, a segmented control in the header (Floor, Alerts, Priorities, What-if, Model) with "Last updated N s ago", machines grouped into three lanes by type with the live alerts as a column on the right. On a phone the rail is hidden, lanes become two-column grids and the segmented control scrolls. Manrope with tabular figures keeps changing numbers from jumping. Tiles cross-fade colour in 250 ms when their status changes, critical tiles breathe (opacity 1 to 0.85 over 2 s), the gauge needle eases in 400 ms, and all of it stops with `prefers-reduced-motion`. Slate blue `#5B7A99` (`#8FB0D1` in dark) is the only accent.

## 3. Architecture
One Python process: FastAPI (`/api/v1`, `/health`, `/docs`) with NiceGUI pages mounted on it. A background task (started in the FastAPI lifespan) replays unseen dataset rows onto the 10 machines every 6 s: it scores them, updates the `machines` table and creates an `alerts` row when a machine becomes critical and has no active alert. The trained model is a 2 MB joblib file loaded once.

```
scripts/train.py → artifacts/model.joblib + eval/outputs/metrics.json + eval/replay.csv
Fleet.tick():  rows → add_features → RandomForest → risk, status, top mode → Postgres (machines, alerts)
UI refresh every 6 s ← plant.machines_view() ← Postgres + in-memory history
```
Layers: `ui/` → `services/` (predictor, fleet, plant, priorities) → `repositories/` → `models/`. `ml/features.py` is shared by training and serving so the two cannot drift apart.

## 4. Every tool and why
| Tool | Why |
|---|---|
| pandas / numpy | tabular data, feature columns |
| scikit-learn | Logistic Regression, Random Forest, metrics, cross-validation, permutation importance |
| joblib | save and load the trained model |
| FastAPI | typed JSON API with automatic `/docs` |
| NiceGUI | Python-only UI: tiles, sliders, drawers, charts, auto refresh |
| ECharts / AG Grid | gauge, heatmap, curves, sortable tables |
| Neon Postgres + SQLAlchemy + Alembic | alerts must persist and be updated by users; migrations keep the schema versioned |
| Docker + Render | one container, free tier |
| pytest + ruff + GitHub Actions | tests and lint on every push |

## 5. Data
UCI AI4I 2020 Predictive Maintenance Dataset (10,000 rows). Per row: product quality type (L 60%, M 30%, H 10%), air temperature [K], process temperature [K], rotational speed [rpm], torque [Nm], tool wear [min], and whether the machine failed (339 failures, 3.4%) plus five failure modes: TWF (tool wear), HDF (heat dissipation), PWF (power), OSF (overstrain), RNF (random). The data is synthetic: it was generated to mimic real machines, with failures defined by engineering rules plus some chance. That is why scores here are high; real plants are messier.

## 6. Model / AI logic in depth
**The split.** 80% train, 20% test, stratified (same failure rate in both) with a fixed seed. The test set is used once, at the end.

**Features I engineered, and the physics behind each.**
- *Temperature difference* = process − air temperature. Heat leaves the process through the air; a small gap means poor cooling (the HDF rule).
- *Power* = torque × angular speed = torque × rpm × 2π / 60 (watts). Too little or too much power is a power failure (PWF).
- *Strain* = torque × tool wear. A worn tool under high torque is overstrained (OSF); the limit depends on quality type.

**Why accuracy misleads.** 96.6% of rows are healthy, so "never fail" is 96.6% accurate and useless. We use **precision** (of the alerts, how many were real), **recall** (of the real failures, how many we caught), **F1** (their balance) and **PR-AUC** (area under the precision-recall curve, threshold-free).

**Imbalance.** Both models use `class_weight="balanced"` so the rare class counts more in the loss.

**Model comparison.** Logistic Regression draws one straight boundary in feature space; the failure rules are bands and products, so it is a weak fit (PR-AUC 0.43). Random Forest averages many decision trees that can cut the space into boxes, so it captures them (PR-AUC 0.88). The winner was chosen by 5-fold cross-validation on training data only, so the test set stayed untouched.

**Threshold.** The model outputs a probability. We pick the cut-off on out-of-fold training predictions by maximising F2 (recall counts four times as much as precision, because a missed failure costs more than a false alarm). Result 0.451. At that point: recall 85.3%, precision 89.2%.

**Failure type.** A second Random Forest has one output per mode (a machine can show more than one). The displayed type is the highest-scoring mode once a machine is on Watch or Critical. RNF is left out: it is random by construction. TWF is hard (PR-AUC 0.072) because tool wear failures happen at a random point in a 200 to 240 minute window.

**Explanation ("why").** For one reading, set each sensor in turn to its typical (median) value, recompute the engineered features, and see how much the risk drops. A big drop means that reading is driving the risk. This "occlusion" method is simple, model-agnostic and costs five extra predictions. Its limit: when two sensors jointly cause a failure, removing one may remove most of the risk, so the numbers are indicative, not exact shares.

**Priority.** `risk x downtime hours (by failure type) x cost per hour (by quality type)`. The hours and rupee costs are assumptions, shown on the page.

## 7. Results
See [RESULTS.md](RESULTS.md). Headline: Random Forest recall 85.3%, precision 89.2%, F1 0.872, PR-AUC 0.88 vs 0.43 for Logistic Regression, on 2,000 unseen rows with 68 failures. Synthetic data; small test failure count.

## 8. Code tour
| File | Role |
|---|---|
| `app/ml/features.py` | feature engineering shared by training and serving |
| `scripts/train.py` | split, cross-validation, threshold, evaluation, saves model and metrics |
| `app/services/predictor.py` | loads the model; `predict`, `explain`, status bands |
| `app/services/fleet.py` | replay loop, history, alert creation |
| `app/repositories/plant.py` | database access |
| `app/ui/pages/floor.py` | tiles, drawer, live feed |
| `app/services/priorities.py` | priority formula and assumptions |

```python
# predictor.explain (core idea)
def explain(row, base_risk):
    effects = []
    for sensor in SENSORS:
        typical = dict(row, **{sensor: median[sensor]})
        effects.append((sensor, base_risk - risk(typical)))   # positive = pushes risk up
    return sorted(effects, key=lambda e: -abs(e[1]))[:3]
```

## 9. STAR story (about 90 seconds)
**Situation:** For a manufacturing interview I wanted to show data science that serves a maintenance supervisor, not just a notebook. **Task:** predict machine failure on a dataset where only 3% of rows fail, and make the result usable. **Action:** I engineered three physics-based features, compared Logistic Regression and Random Forest with class balancing, picked the model on cross-validation only, tuned the alert threshold for recall, added a failure-type model and an occlusion-based explanation, and wrapped it in a live dashboard with persistent alerts and a cost-ranked priority list. **Result:** recall 85% and precision 89% on unseen rows (PR-AUC 0.88 vs 0.43), live on a free tier, and I report honestly that tool-wear failures are nearly random in the data.

## 10. Interview questions with model answers

**Basics**
1. *What does PlantPulse do?* Scores machines from sensor readings, predicts failure and likely failure type, explains why, raises alerts, ranks maintenance by expected cost.
2. *What is predictive maintenance?* Fixing a machine when data says it is about to fail, instead of on a fixed calendar (preventive) or after it breaks (reactive).
3. *What data did you use?* UCI AI4I 2020: 10,000 synthetic machine runs with five sensor inputs and failure labels.
4. *Why is accuracy useless here?* 96.6% of rows are healthy. Predicting "no failure" always scores 96.6% and catches none.
5. *Define precision and recall in this context.* Precision: of the machines I alerted on, the share that really failed. Recall: of the machines that really failed, the share I alerted on.

**Modelling**
6. *Why Random Forest over Logistic Regression?* Failure rules are non-linear bands and products. A forest captures them (PR-AUC 0.88); a linear model cannot (0.43).
7. *How did you handle class imbalance?* `class_weight="balanced"` (balanced_subsample for the forest) and stratified splits. Metrics that ignore the majority class.
8. *Why choose the model on cross-validation and not on the test set?* Choosing on the test set leaks it into model selection and makes the final score optimistic. The test set is touched once.
9. *How did you set the threshold?* Maximised F2 on out-of-fold training predictions, because missing a failure costs more than a false alarm. 0.451.
10. *What is PR-AUC and why not ROC-AUC?* Area under the precision-recall curve. With 3% positives ROC-AUC looks flattering because true negatives dominate; PR-AUC focuses on the positive class.
11. *Why those engineered features?* Each encodes a physical mechanism: temperature gap (cooling), power = torque x angular speed, strain = torque x wear. Two of them are among the model's top three features.
12. *Why exclude RNF?* Random failures are random by construction; no sensor can predict them. Including them only adds noise.
13. *Why is tool wear failure poorly predicted?* In this dataset it strikes at a random point between 200 and 240 min of wear. Sensors can say "in the window", not "now". PR-AUC 0.07.
14. *How does the explanation work and what are its limits?* Occlusion: replace one sensor by its median and see the risk drop. It ignores interactions between sensors, so read it as a guide.
15. *Did you check for leakage?* Test set untouched until the end; model and threshold chosen on training data; no ID or label-derived columns in the features.

**Evaluation and honesty**
16. *How good is it really?* On 2,000 unseen rows: recall 85.3%, precision 89.2%, 10 missed failures and 7 false alarms out of 68 failures.
17. *Is that realistic for a real plant?* No. The data is synthetic with rule-based failures, so real plants would score lower. The value is the method and the workflow.
18. *Why did Logistic Regression get worse with the tuned threshold?* The threshold was tuned on training out-of-fold data, and for a weak model the optimum does not transfer; it shows thresholds are estimates. I report both.
19. *Is 68 test failures enough?* It is small. Metrics have a margin of a few points; I say so rather than quote three decimals as truth.

**Engineering**
20. *How does the live view work?* A background task replays unseen rows every 6 s, scores 10 machines in one batch (about 26 ms), updates Postgres, and creates alerts; the UI refreshes on a timer.
21. *Why store alerts in Postgres?* They are state people change (acknowledge, resolve) and must survive restarts and be shared across users.
22. *Why avoid duplicate alerts?* A machine gets a new alert only if it is critical and has no open or acknowledged alert, so the feed is not spammed every tick.
23. *How do you keep training and serving consistent?* One `add_features` function used by both, plus a test that column order matches.
24. *How would this scale?* Replace the replay with a real stream (MQTT, Kafka), score in micro-batches, store readings in a time-series table, add model monitoring and retraining.
25. *What would you monitor in production?* Input drift per sensor, alert precision (did the alerted machine really fail?), and calibration of the risk score.
26. *How did you use domain knowledge for a glass-lined reactor maker?* Equivalent signals are temperature gap, agitator speed and torque, and wear on seals or agitators; the same pipeline applies with the plant's own sensors and failure labels.
27. *Business value?* A missed failure stops the line; a false alarm costs an inspection. The priority list puts expected cost in rupees next to each machine so the supervisor starts with the biggest exposure.

**The three most instructive errors**
28. *Alembic could not connect while the app could.* The app had a local DNS workaround (libpq `hostaddr`); the migration tool built its own engine without it. Fix: pass the same connect args in `alembic/env.py`. Lesson: every code path that opens a connection needs the same configuration.
29. *The "Worn tool" preset showed Healthy.* It looked like a bug but the data was the cause: tool-wear failures are random inside a 200 to 240 min window (PR-AUC 0.07). I kept the finding, moved the preset into the window where the model shows Watch, and documented it. Lesson: when a model disagrees with your intuition, check the data-generating process before touching code.
30. *"Coroutine never awaited" in a test.* An async refreshable was called from a sync page function. I made the builders plain functions. Lesson: do not mix async UI refreshables into synchronous page builders without awaiting them.

## 11. Coding / pseudo-code questions

**a) Engineered features**
```python
df["temp_diff"] = df.process_temp - df.air_temp
df["power_w"] = df.torque * df.rpm * 2 * np.pi / 60
df["strain"] = df.torque * df.tool_wear
```

**b) Stratified split and balanced model**
```python
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.2, stratify=y, random_state=42)
rf = RandomForestClassifier(n_estimators=200, class_weight="balanced_subsample", random_state=42).fit(Xtr, ytr)
```

**c) Choose a threshold that favours recall**
```python
p, r, t = precision_recall_curve(y_oof, proba_oof)
f2 = 5*p*r / (4*p + r + 1e-12)
threshold = t[np.argmax(f2[:-1])]
```

**d) Confusion matrix and the four rates**
```python
tn, fp, fn, tp = confusion_matrix(y, proba >= thr).ravel()
precision, recall = tp/(tp+fp), tp/(tp+fn)
```

**e) Occlusion explanation**
```python
base = model.predict_proba(x)[0, 1]
for col in SENSORS:
    x2 = x.copy(); x2[col] = median[col]
    effect[col] = base - model.predict_proba(x2)[0, 1]
```

**f) Avoid duplicate alerts**
```sql
INSERT INTO alerts (machine_id, risk, status)
SELECT :m, :r, 'open'
WHERE NOT EXISTS (SELECT 1 FROM alerts WHERE machine_id = :m AND status IN ('open','acknowledged'));
```

## 12. How this scales, and honest limitations
Scale: stateless app and a 2 MB model; run replicas, put readings in a time-series store, stream scoring. Limits: synthetic data; 68 test failures; TWF near random; simulated plant; priority assumptions; no authentication; one global threshold (a plant would tune it per machine type and per cost of downtime).

## 13. Glossary
- **Precision / recall / F1:** share of alerts that are real / share of failures caught / their harmonic mean.
- **PR-AUC:** area under the precision-recall curve; threshold-free score for rare events.
- **Class imbalance:** one class is much rarer than the other (3% failures).
- **Stratified split:** train and test keep the same class proportions.
- **Cross-validation:** repeat training on different folds of the training data to estimate performance without touching the test set.
- **Out-of-fold prediction:** a prediction for a row made by a model that did not train on that row.
- **Threshold:** probability above which we raise an alert.
- **Permutation importance:** how much a metric drops when one feature is shuffled.
- **Occlusion:** replacing one input with a typical value to see how much the output changes.
- **TWF, HDF, PWF, OSF, RNF:** tool wear, heat dissipation, power, overstrain, random failure.
