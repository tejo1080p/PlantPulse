"""Thin HTTP layer: validate input, call a service, return a schema."""

import asyncio

from fastapi import APIRouter, HTTPException, Query, Request

from app.core.ratelimit import limiter
from app.schemas.api import AlertAction, AlertOut, MachineOut, PredictionOut, PriorityOut, Reading
from app.services import plant
from app.services.predictor import get_predictor, load_metrics
from app.services.priorities import COST_PER_HOUR_INR, DOWNTIME_HOURS, FORMULA

router = APIRouter(prefix="/api/v1")


@router.post("/predict", response_model=PredictionOut, tags=["model"], summary="Score one sensor reading (what-if)")
@limiter.limit("60/minute")
def predict(request: Request, reading: Reading) -> dict:
    p = get_predictor()
    row = reading.model_dump()
    pred = p.predict(row, explain=True)
    return {
        "risk": pred.risk,
        "status": pred.status,
        "threshold": p.threshold,
        "top_mode": pred.top_mode,
        "mode_name": pred.mode_name,
        "hint": pred.hint,
        "mode_probs": pred.mode_probs,
        "reasons": pred.reasons,
    }


@router.get("/machines", response_model=list[MachineOut], tags=["plant"], summary="All machines with latest risk")
async def machines() -> list[dict]:
    return await asyncio.to_thread(plant.machines_view)


@router.get("/machines/{machine_id}", response_model=PredictionOut, tags=["plant"], summary="Why a machine is flagged")
async def machine_detail(machine_id: str) -> dict:
    ms = {m["id"]: m for m in await asyncio.to_thread(plant.machines_view)}
    m = ms.get(machine_id)
    if m is None or not m["reading"]:
        raise HTTPException(404, "Unknown machine")
    p = get_predictor()
    row = {**m["reading"], "type": m["type"]}
    pred = p.predict(row, explain=True)
    return {
        "risk": pred.risk,
        "status": pred.status,
        "threshold": p.threshold,
        "top_mode": pred.top_mode,
        "mode_name": pred.mode_name,
        "hint": pred.hint,
        "mode_probs": pred.mode_probs,
        "reasons": pred.reasons,
    }


@router.get("/alerts", response_model=list[AlertOut], tags=["plant"], summary="Alerts, newest first")
async def alerts(status: str | None = Query(None, pattern="^(active|open|acknowledged|resolved)$")) -> list[dict]:
    return await asyncio.to_thread(plant.alerts_view, status)


@router.post("/alerts/{alert_id}", tags=["plant"], summary="Acknowledge or resolve an alert")
async def alert_action(alert_id: int, body: AlertAction) -> dict:
    ok = await asyncio.to_thread(plant.update_alert, alert_id, body.action)
    if not ok:
        raise HTTPException(404, "Unknown alert")
    return {"ok": True}


@router.get("/priorities", response_model=list[PriorityOut], tags=["plant"], summary="Maintenance priority list")
async def priorities() -> list[dict]:
    return await asyncio.to_thread(plant.priority_view)


@router.get("/priorities/assumptions", tags=["plant"], summary="Formula and assumed costs behind the priority list")
def priority_assumptions() -> dict:
    return {
        "formula": FORMULA,
        "downtime_hours_by_failure": DOWNTIME_HOURS,
        "cost_per_hour_inr_by_type": COST_PER_HOUR_INR,
    }


@router.get("/model/metrics", tags=["model"], summary="Evaluation metrics on the held-out test set")
def model_metrics() -> dict:
    m = load_metrics()
    if not m:
        raise HTTPException(404, "Metrics not available")
    return m
