"""Alerts: every machine that crossed the threshold, with acknowledge and resolve."""

import asyncio

from nicegui import ui

from app.services import plant
from app.ui import theme

FILTERS = {"active": "Active", "resolved": "Resolved", "all": "All"}
KIND = {"open": "danger", "acknowledged": "warning", "resolved": "success"}


@ui.page("/alerts")
def alerts_page() -> None:
    with theme.page_shell("/alerts", "Alerts", "Machines that crossed the alert threshold"):
        state = {"filter": "active"}
        dialog, body = theme.side_panel()

        def show(a: dict) -> None:
            body.clear()
            with body:
                ui.label(f"{a['machine_name']} ({a['machine_id']})").classes("t20 w600")
                theme.pill(a["status"].title(), KIND[a["status"]])
                ui.label(f"Risk {a['risk']}% · {a['mode_name'] or 'cause unclear'}").classes("t14")
                ui.label(f"Raised {a['created']}").classes("t12 text2")

                async def act(action: str) -> None:
                    await asyncio.to_thread(plant.update_alert, a["id"], action)
                    ui.notify("Alert updated", type="positive")
                    dialog.close()
                    grid_area.refresh()

                with ui.row().classes("gap-2"):
                    if a["status"] == "open":
                        ui.button("Acknowledge", on_click=lambda: act("acknowledge")).props("outline no-caps")
                    if a["status"] != "resolved":
                        ui.button("Mark resolved", on_click=lambda: act("resolve")).props(
                            "unelevated no-caps color=primary"
                        )
            dialog.open()

        ui.toggle(
            FILTERS, value="active", on_change=lambda e: (state.update(filter=e.value), grid_area.refresh())
        ).props("no-caps unelevated toggle-color=primary")

        @ui.refreshable
        def grid_area() -> None:
            f = None if state["filter"] == "all" else state["filter"]
            items = plant.alerts_view(f, 200)
            if not items:
                theme.empty_state(
                    "No alerts here yet. They appear when a machine's risk crosses the threshold.",
                    icon="notifications_off",
                )
                return
            rows = [
                {
                    "id": a["id"],
                    "machine_id": a["machine_id"],
                    "machine_name": a["machine_name"],
                    "risk": round(a["risk"] * 100, 1),
                    "mode_name": a["mode_name"] or "cause unclear",
                    "status": theme.pill_html(a["status"].title(), KIND[a["status"]]),
                    "status_raw": a["status"],
                    "created": a["created_at"][:19].replace("T", " ") + " UTC",
                }
                for a in items
            ]
            cols = [
                {"headerName": "Machine", "field": "machine_name"},
                {"headerName": "ID", "field": "machine_id", "maxWidth": 110},
                {"headerName": "Risk (%)", "field": "risk", "numeric": True, "maxWidth": 120},
                {"headerName": "Likely failure", "field": "mode_name"},
                {"headerName": "Status", "field": "status", "maxWidth": 150, "filter": False},
                {"headerName": "Raised", "field": "created"},
            ]
            theme.aggrid(
                rows,
                cols,
                html_cols=[4],
                height="520px",
                on_row_click=lambda d: show(
                    {
                        **next(a for a in items if a["id"] == d["id"]),
                        "risk": d["risk"],
                        "created": d["created"],
                        "status": d["status_raw"],
                    }
                ),
            )

        grid_area()
        ui.timer(10, grid_area.refresh)
