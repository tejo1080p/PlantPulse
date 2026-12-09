"""The simulated plant: 10 machines fed with held-out sensor rows (live replay), risk scoring and alert raising."""

import asyncio
import logging
import random
import time
from collections import deque
from pathlib import Path

import pandas as pd

from app.core.config import get_settings
from app.core.db import session_scope
from app.repositories import plant as repo
from app.services.predictor import get_predictor

logger = logging.getLogger("plantpulse")
REPLAY_PATH = Path(__file__).resolve().parents[2] / "eval" / "replay.csv"
HISTORY_LEN = 40
MACHINES = [  # id, name, quality type
    ("PP-101", "Lathe 1", "L"),
    ("PP-102", "Lathe 2", "L"),
    ("PP-103", "Milling 1", "L"),
    ("PP-104", "Milling 2", "L"),
    ("PP-105", "Drill 1", "L"),
    ("PP-106", "Press 1", "M"),
    ("PP-107", "Press 2", "M"),
    ("PP-108", "Grinder 1", "M"),
    ("PP-109", "CNC 1", "H"),
    ("PP-110", "CNC 2", "H"),
]
SENSOR_COLS = ["air_temp_k", "process_temp_k", "rpm", "torque_nm", "tool_wear_min"]


class Fleet:
    def __init__(self) -> None:
        df = pd.read_csv(REPLAY_PATH)
        self.pools = {t: g for t, g in df.groupby("type")}
        self.fail_pools = {t: g[g["failure"] == 1] for t, g in self.pools.items()}
        self.history: dict[str, deque] = {m[0]: deque(maxlen=HISTORY_LEN) for m in MACHINES}
        self.rng = random.Random(42)
        self.last_tick: float | None = None
        self.ticks = 0

    def _row(self, machine_type: str, stress: bool) -> dict:
        pool = (
            self.fail_pools[machine_type] if stress and len(self.fail_pools[machine_type]) else self.pools[machine_type]
        )
        r = pool.iloc[self.rng.randrange(len(pool))]
        out = {c: float(r[c]) for c in SENSOR_COLS}
        out["type"] = machine_type
        out["rpm"] = float(r["rpm"])
        return out

    def seed(self) -> None:
        with session_scope() as s:
            if repo.count_machines(s) == 0:
                from app.models import Machine

                for mid, name, t in MACHINES:
                    s.add(Machine(id=mid, name=name, type=t, reading={}, risk=0.0, status="ok"))
        self.tick(initial=True)

    def tick(self, initial: bool = False) -> None:
        """Give every machine its next reading, score it, store it, and raise alerts."""
        pred = get_predictor()
        frac = get_settings().replay_stress_fraction
        rows = [self._row(t, stress=(not initial) and self.rng.random() < frac) for _, _, t in MACHINES]
        preds = pred.predict_many(rows)
        now = time.time()
        with session_scope() as s:
            for (mid, _, _), row, p in zip(MACHINES, rows, preds, strict=True):
                self.history[mid].append({"t": now, "risk": p.risk, **{c: row[c] for c in SENSOR_COLS}})
                repo.upsert_machine_state(s, mid, row, p.risk, p.top_mode, p.status)
                if p.status == "critical" and not repo.open_alert_exists(s, mid):
                    repo.create_alert(s, mid, p.risk, p.top_mode, row)
        self.last_tick = now
        self.ticks += 1

    async def run(self) -> None:
        interval = get_settings().replay_interval_s
        while True:
            await asyncio.sleep(interval)
            try:
                await asyncio.to_thread(self.tick)
            except Exception:  # keep the loop alive; the next tick will retry
                logger.exception("replay tick failed")


_fleet: Fleet | None = None


def get_fleet() -> Fleet:
    global _fleet
    if _fleet is None:
        _fleet = Fleet()
    return _fleet
