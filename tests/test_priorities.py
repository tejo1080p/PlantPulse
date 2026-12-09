from app.services.priorities import COST_PER_HOUR_INR, DOWNTIME_HOURS, priority_score


def test_priority_is_risk_times_hours_times_cost():
    assert priority_score(0.5, "OSF", "H") == 0.5 * DOWNTIME_HOURS["OSF"] * COST_PER_HOUR_INR["H"]


def test_unknown_mode_uses_default_hours():
    assert priority_score(1.0, None, "L") == 4.0 * COST_PER_HOUR_INR["L"]


def test_higher_quality_line_costs_more_for_same_risk():
    assert priority_score(0.3, "HDF", "H") > priority_score(0.3, "HDF", "L")
