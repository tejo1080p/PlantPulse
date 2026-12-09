"""Request and response shapes for the API."""

from typing import Literal

from pydantic import BaseModel, Field


class Reading(BaseModel):
    type: Literal["L", "M", "H"] = Field(description="Product quality variant", examples=["M"])
    air_temp_k: float = Field(ge=280, le=320, description="Air temperature in kelvin", examples=[300.0])
    process_temp_k: float = Field(ge=290, le=330, description="Process temperature in kelvin", examples=[310.5])
    rpm: float = Field(ge=500, le=4000, description="Rotational speed in rpm", examples=[1500])
    torque_nm: float = Field(ge=0, le=120, description="Torque in newton metres", examples=[40.0])
    tool_wear_min: float = Field(ge=0, le=400, description="Minutes of tool wear", examples=[120])


class Reason(BaseModel):
    sensor: str
    label: str
    value: float
    effect: float = Field(
        description="How much the failure risk falls if this reading were typical (positive = raises risk)"
    )


class PredictionOut(BaseModel):
    risk: float = Field(description="Probability of failure, 0 to 1")
    status: Literal["ok", "watch", "critical"]
    threshold: float
    top_mode: str | None
    mode_name: str | None
    hint: str | None
    mode_probs: dict[str, float]
    reasons: list[Reason]


class MachineOut(BaseModel):
    id: str
    name: str
    type: str
    reading: dict
    risk: float
    status: str
    top_mode: str | None
    mode_name: str | None
    history: list[float]
    updated_at: str | None


class AlertOut(BaseModel):
    id: int
    machine_id: str
    machine_name: str | None = None
    risk: float
    mode: str | None
    mode_name: str | None
    status: str
    created_at: str


class AlertAction(BaseModel):
    action: Literal["acknowledge", "resolve"]


class PriorityOut(BaseModel):
    machine_id: str
    name: str
    type: str
    risk: float
    mode: str | None
    expected_hours: float
    cost_per_hour_inr: int
    priority_inr: float
