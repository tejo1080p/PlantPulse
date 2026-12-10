# PlantPulse review (before the redesign)

| Area | Finding | Severity | Fix | Status |
|---|---|---|---|---|
| Security | `POST /api/v1/predict` runs the model with explanations on every call and had no rate limit, so one client could keep the CPU busy | medium | 60 requests per minute per client (slowapi), with a test | done |
| Security | `POST /api/v1/alerts/{id}` is open: anyone can acknowledge or resolve an alert. This is a public demo with simulated machines, so there is no real plant to protect | low | Accepted and noted; a real deployment would put authentication in front | accepted |
| Correctness | Input ranges are checked by the schema (temperature, rpm, torque, wear) and bad values return 422 | none | already covered by `test_predict_validates_input` | done |
| Correctness | The plant floor rebuilt every tile on each refresh, so colours could not fade and the page flickered | low | Tiles are created once and updated in place; status changes cross-fade | done |
| Correctness | The what-if gauge did not follow the light/dark toggle | low | The gauge is now a themed chart that rebuilds on toggle | done |
| Tests | No browser tests for the floor, the drawer, the filter or what-if | medium | 7 Playwright tests in `tests/e2e`, run with `E2E_BASE_URL` | done |
| Performance | Floor page held a refreshable that re-queried alerts every tick and rebuilt the feed even when nothing changed | low | The feed rebuilds only when alert ids or statuses change | done |
| Docs | README and RESULTS test counts out of date after new tests | low | Updated from the pytest run | done |
| Data and model | Model, threshold and metrics untouched, so RESULTS numbers stand | none | none | done |
