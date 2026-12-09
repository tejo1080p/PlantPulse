"""Database access for machines and alerts."""

from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Alert, Machine

OPEN_STATES = ("open", "acknowledged")


def list_machines(s: Session) -> list[Machine]:
    return list(s.scalars(select(Machine).order_by(Machine.id)))


def get_machine(s: Session, machine_id: str) -> Machine | None:
    return s.get(Machine, machine_id)


def count_machines(s: Session) -> int:
    return s.scalar(select(func.count()).select_from(Machine)) or 0


def upsert_machine_state(
    s: Session, machine_id: str, reading: dict, risk: float, top_mode: str | None, status: str
) -> None:
    s.execute(
        update(Machine)
        .where(Machine.id == machine_id)
        .values(reading=reading, risk=risk, top_mode=top_mode, status=status, updated_at=datetime.now(UTC))
    )


def open_alert_exists(s: Session, machine_id: str) -> bool:
    q = select(func.count()).select_from(Alert).where(Alert.machine_id == machine_id, Alert.status.in_(OPEN_STATES))
    return (s.scalar(q) or 0) > 0


def create_alert(s: Session, machine_id: str, risk: float, mode: str | None, reading: dict) -> Alert:
    a = Alert(machine_id=machine_id, risk=risk, mode=mode, reading=reading, status="open")
    s.add(a)
    s.flush()
    return a


def list_alerts(s: Session, status: str | None = None, limit: int = 100) -> list[Alert]:
    q = select(Alert).order_by(Alert.created_at.desc()).limit(limit)
    if status == "active":
        q = q.where(Alert.status.in_(OPEN_STATES))
    elif status:
        q = q.where(Alert.status == status)
    return list(s.scalars(q))


def set_alert_status(s: Session, alert_id: int, status: str) -> Alert | None:
    a = s.get(Alert, alert_id)
    if a is None:
        return None
    a.status = status
    a.updated_at = datetime.now(UTC)
    s.flush()
    return a


def alert_counts(s: Session) -> dict[str, int]:
    rows = s.execute(select(Alert.status, func.count()).group_by(Alert.status)).all()
    return {k: v for k, v in rows}
