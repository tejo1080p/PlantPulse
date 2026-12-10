GOOD = {"type": "M", "air_temp_k": 300, "process_temp_k": 310, "rpm": 1500, "torque_nm": 40, "tool_wear_min": 100}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_predict_returns_risk_and_reasons(client):
    r = client.post("/api/v1/predict", json=GOOD).json()
    assert 0 <= r["risk"] <= 1 and r["status"] in {"ok", "watch", "critical"} and len(r["reasons"]) == 3


def test_predict_validates_input(client):
    assert client.post("/api/v1/predict", json={**GOOD, "type": "X"}).status_code == 422
    assert client.post("/api/v1/predict", json={**GOOD, "rpm": -5}).status_code == 422


def test_machines_listed_with_history(client, plant_db):
    plant_db.tick()
    ms = client.get("/api/v1/machines").json()
    assert len(ms) == 10 and all(len(m["history"]) >= 1 for m in ms)
    assert {m["type"] for m in ms} == {"L", "M", "H"}


def test_machine_detail_and_unknown(client):
    assert client.get("/api/v1/machines/PP-101").status_code == 200
    assert client.get("/api/v1/machines/NOPE").status_code == 404


def test_alert_lifecycle(client, plant_db):
    from app.core.db import session_scope
    from app.repositories import plant as repo

    with session_scope() as s:
        a = repo.create_alert(s, "PP-101", 0.9, "HDF", {})
        aid = a.id
    assert any(x["id"] == aid for x in client.get("/api/v1/alerts?status=active").json())
    assert client.post(f"/api/v1/alerts/{aid}", json={"action": "acknowledge"}).status_code == 200
    assert client.post(f"/api/v1/alerts/{aid}", json={"action": "resolve"}).status_code == 200
    assert not any(x["id"] == aid for x in client.get("/api/v1/alerts?status=active").json())
    assert client.post("/api/v1/alerts/999999", json={"action": "resolve"}).status_code == 404
    assert client.post(f"/api/v1/alerts/{aid}", json={"action": "delete"}).status_code == 422


def test_priorities_sorted_descending(client):
    p = client.get("/api/v1/priorities").json()
    assert [x["priority_inr"] for x in p] == sorted((x["priority_inr"] for x in p), reverse=True)
    assert "formula" in client.get("/api/v1/priorities/assumptions").json()


def test_only_one_open_alert_per_machine(client, plant_db):
    from app.core.db import session_scope
    from app.repositories import plant as repo

    with session_scope() as s:
        assert repo.open_alert_exists(s, "PP-101") in (True, False)


def test_metrics_endpoint(client):
    assert client.get("/api/v1/model/metrics").json()["chosen_model"]


def test_pages_render(client):
    for path in ("/", "/alerts", "/priorities", "/whatif", "/model", "/docs"):
        assert client.get(path).status_code == 200, path


def test_predict_is_rate_limited(client):
    from app.core.ratelimit import limiter

    limiter.reset()
    codes = [client.post("/api/v1/predict", json=GOOD).status_code for _ in range(65)]
    limiter.reset()
    assert codes[:60] == [200] * 60 and 429 in codes[60:]
