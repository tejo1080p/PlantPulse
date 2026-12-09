"""Maintenance priority: probability of failure x expected downtime cost. Assumptions are shown in the UI."""

# Assumed values (not from the dataset): hours the line stops for each failure type, cost per hour by quality type.
DOWNTIME_HOURS = {"TWF": 2.0, "HDF": 6.0, "PWF": 4.0, "OSF": 8.0}
DEFAULT_HOURS = 4.0
COST_PER_HOUR_INR = {"L": 15_000, "M": 30_000, "H": 60_000}
FORMULA = "priority (INR) = failure risk x expected downtime hours x cost per hour"


def priority_score(risk: float, mode: str | None, machine_type: str) -> float:
    hours = DOWNTIME_HOURS.get(mode or "", DEFAULT_HOURS)
    return round(risk * hours * COST_PER_HOUR_INR[machine_type], 0)
