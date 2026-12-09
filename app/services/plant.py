"""Read models for the UI and API: machines with history, alerts with names, maintenance priorities."""

from app.core.config import get_settings
from app.core.db import session_scope
from app.ml.features import MODE_NAMES
from app.repositories import plant as repo
from app.services import priorities
from app.services.fleet import get_fleet


def machines_view() -> list[dict]:
    fleet = get_fleet()
    with session_scope() as s:
        rows = repo.list_machines(s)
        return [
            {
                "id": m.id,
                "name": m.name,
                "type": m.type,
                "reading": m.reading or {},
                "risk": m.risk,
                "status": m.status,
                "top_mode": m.top_mode,
                "mode_name": MODE_NAMES.get(m.top_mode) if m.top_mode else None,
                "history": [round(h["risk"], 4) for h in fleet.history.get(m.id, [])],
                "updated_at": m.updated_at.isoformat() if m.updated_at else None,
            }
            for m in rows
        ]


def alerts_view(status: str | None = None, limit: int = 100) -> list[dict]:
    with session_scope() as s:
        names = {m.id: m.name for m in repo.list_machines(s)}
        return [
            {
                "id": a.id,
                "machine_id": a.machine_id,
                "machine_name": names.get(a.machine_id),
                "risk": a.risk,
                "mode": a.mode,
                "mode_name": MODE_NAMES.get(a.mode) if a.mode else None,
                "status": a.status,
                "created_at": a.created_at.isoformat(),
            }
            for a in repo.list_alerts(s, status, limit)
        ]


def update_alert(alert_id: int, action: str) -> bool:
    status = {"acknowledge": "acknowledged", "resolve": "resolved"}[action]
    with session_scope() as s:
        return repo.set_alert_status(s, alert_id, status) is not None


def priority_view() -> list[dict]:
    out = []
    for m in machines_view():
        mode = m["top_mode"]
        hours = priorities.DOWNTIME_HOURS.get(mode or "", priorities.DEFAULT_HOURS)
        out.append(
            {
                "machine_id": m["id"],
                "name": m["name"],
                "type": m["type"],
                "risk": m["risk"],
                "mode": mode,
                "expected_hours": hours,
                "cost_per_hour_inr": priorities.COST_PER_HOUR_INR[m["type"]],
                "priority_inr": priorities.priority_score(m["risk"], mode, m["type"]),
            }
        )
    out.sort(key=lambda d: -d["priority_inr"])
    return out


def summary() -> dict:
    ms = machines_view()
    fleet = get_fleet()
    return {
        "machines": len(ms),
        "critical": sum(1 for m in ms if m["status"] == "critical"),
        "watch": sum(1 for m in ms if m["status"] == "watch"),
        "ok": sum(1 for m in ms if m["status"] == "ok"),
        "ticks": fleet.ticks,
        "last_tick": fleet.last_tick,
        "interval_s": get_settings().replay_interval_s,
    }
