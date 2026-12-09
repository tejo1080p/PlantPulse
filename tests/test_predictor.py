from app.services.predictor import get_predictor, load_metrics

TYPICAL = {
    "type": "M",
    "air_temp_k": 300.0,
    "process_temp_k": 310.0,
    "rpm": 1500,
    "torque_nm": 40.0,
    "tool_wear_min": 100,
}
OVERSTRAIN = {
    "type": "L",
    "air_temp_k": 300.0,
    "process_temp_k": 310.0,
    "rpm": 1400,
    "torque_nm": 68.0,
    "tool_wear_min": 200,
}
POOR_COOLING = {
    "type": "L",
    "air_temp_k": 302.5,
    "process_temp_k": 310.8,
    "rpm": 1300,
    "torque_nm": 55.0,
    "tool_wear_min": 100,
}


def test_typical_machine_is_healthy():
    p = get_predictor().predict(TYPICAL)
    assert p.status == "ok" and p.top_mode is None and p.risk < 0.1


def test_overstrain_is_critical_and_named():
    p = get_predictor().predict(OVERSTRAIN)
    assert p.status == "critical" and p.top_mode == "OSF"


def test_poor_cooling_is_heat_dissipation():
    assert get_predictor().predict(POOR_COOLING).top_mode == "HDF"


def test_explanation_lists_top_three_sorted_by_size():
    r = get_predictor().predict(OVERSTRAIN, explain=True).reasons
    assert len(r) == 3
    assert abs(r[0]["effect"]) >= abs(r[1]["effect"]) >= abs(r[2]["effect"])
    assert r[0]["sensor"] in {"torque_nm", "tool_wear_min", "rpm"}


def test_threshold_and_status_bands():
    p = get_predictor()
    assert p.status_for(p.threshold + 0.01) == "critical"
    assert p.status_for(p.threshold * 0.6) == "watch"
    assert p.status_for(0.0) == "ok"


def test_batch_matches_single():
    p = get_predictor()
    a = p.predict_many([TYPICAL, OVERSTRAIN])
    assert a[0].risk == p.predict(TYPICAL).risk and a[1].risk == p.predict(OVERSTRAIN).risk


def test_saved_metrics_are_consistent():
    m = load_metrics()
    best = m["chosen_model"]
    c = m["models"][best]["at_tuned"]["confusion"]
    assert c["tp"] + c["fn"] == m["test_failures"]
    assert c["tp"] + c["fp"] + c["tn"] + c["fn"] == m["n_test"]
