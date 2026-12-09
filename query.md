### Project 3: PlantPulse — Predictive Maintenance Dashboard
Repo: `tejo1080p/PlantPulse` · New. (Built for a manufacturing company interview: GMM Pfaudler makes glass-lined reactors and industrial equipment.)

**Purpose:** a maintenance supervisor sees which machines are likely to fail soon, the likely failure type, and what to fix first, before a breakdown stops the line.

**Data:** UCI AI4I 2020 Predictive Maintenance Dataset (id 601; `ucimlrepo` or direct download from archive.ics.uci.edu): 10,000 rows; air and process temperature, rotational speed, torque, tool wear; machine failure plus failure types TWF, HDF, PWF, OSF, RNF. Failures are about 3% of rows.

**Model**
- Binary model (failure vs not) and failure-type model (TWF, HDF, PWF, OSF; leave RNF out and explain why: random failures are not predictable from sensors).
- Compare Logistic Regression and Random Forest with class balancing (`class_weight="balanced"`); stratified split; tune the decision threshold for recall.
- Feature engineering: temperature difference (process − air), power (torque × angular speed), strain (torque × tool wear). Explain each physically in the GUIDE.
- Metrics: precision, recall, F1, PR-AUC, confusion matrix. Explain why accuracy misleads here.
- Per-prediction explanation: top contributing features (permutation importance or a simple local explanation; SHAP only if it installs light).

**Phase A**
1. Plant overview: 10 simulated machines as tiles coloured by risk (green/amber/red), each with current readings and predicted failure type.
2. What-if tool: sliders for the 5 sensor inputs → live risk and failure type + top reasons.
3. Alerts list (Postgres): machines over threshold, with acknowledge/resolve buttons.
4. Model page: metrics table, confusion matrix chart, LR vs RF comparison.

**Phase B**
5. Live replay: background task feeds held-out rows to the 10 machines every few seconds so tiles update (keep CPU light).
6. Maintenance priority list: risk × assumed downtime cost per machine type (L/M/H from the dataset), with the formula shown.

**Evaluation:** metrics on the held-out test set in `RESULTS.md`, plus the chosen threshold and why.

