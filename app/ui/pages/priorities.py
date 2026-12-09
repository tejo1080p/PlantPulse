"""Maintenance priorities: risk x expected downtime x cost per hour, with the formula and assumptions shown."""

from nicegui import ui

from app.services import plant
from app.services.priorities import COST_PER_HOUR_INR, DOWNTIME_HOURS, FORMULA
from app.ui import theme


@ui.page("/priorities")
def priorities_page() -> None:
    with theme.page_shell("/priorities", "Priorities", "What to fix first, ranked by expected cost of failure"):
        with ui.card().classes("card gap-2 w-full"):
            theme.section_title(
                "How the ranking works", "Assumptions, not measured values: replace them with your plant's numbers"
            )
            ui.label(FORMULA).classes("t14 w600 num")
            with ui.row().classes("gap-8 flex-wrap"):
                with ui.column().classes("gap-1"):
                    ui.label("Downtime hours by failure type").classes("t12 text2")
                    for k, v in DOWNTIME_HOURS.items():
                        ui.label(f"{k}: {v:g} h").classes("t14 num")
                with ui.column().classes("gap-1"):
                    ui.label("Cost per hour by quality type").classes("t12 text2")
                    for k, v in COST_PER_HOUR_INR.items():
                        ui.label(f"{k}: ₹{v:,}").classes("t14 num")

        @ui.refreshable
        def table() -> None:
            items = plant.priority_view()
            rows = [
                {
                    "rank": i + 1,
                    "machine": f"{p['name']} ({p['machine_id']})",
                    "type": p["type"],
                    "risk": round(p["risk"] * 100, 1),
                    "mode": p["mode"] or "none",
                    "hours": p["expected_hours"],
                    "cost": p["cost_per_hour_inr"],
                    "priority": int(p["priority_inr"]),
                }
                for i, p in enumerate(items)
            ]
            cols = [
                {"headerName": "#", "field": "rank", "numeric": True, "maxWidth": 80},
                {"headerName": "Machine", "field": "machine"},
                {"headerName": "Type", "field": "type", "maxWidth": 90},
                {"headerName": "Risk (%)", "field": "risk", "numeric": True},
                {"headerName": "Likely failure", "field": "mode", "maxWidth": 140},
                {"headerName": "Downtime (h)", "field": "hours", "numeric": True},
                {
                    "headerName": "Cost (₹/h)",
                    "field": "cost",
                    "numeric": True,
                    "valueFormatter": "value.toLocaleString('en-IN')",
                },
                {
                    "headerName": "Priority (₹)",
                    "field": "priority",
                    "numeric": True,
                    "valueFormatter": "value.toLocaleString('en-IN')",
                },
            ]
            theme.aggrid(rows, cols, height="480px", page_size=10)

        with ui.card().classes("card w-full"):
            theme.section_title("Priority list", "Updates as new readings arrive")
            ui.timer(8, table.refresh)
            table()
