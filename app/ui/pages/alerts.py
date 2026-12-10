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
                with ui.row().classes("items-start justify-between w-full no-wrap"):
                    ui.label(f"{a['machine_name']} ({a['machine_id']})").classes("t22 w800")
                    theme.button(icon="close", on_click=dialog.close, kind="ghost").props(
                        "round aria-label=Close"
                    ).classes("icon-btn")
                theme.pill(a["status"].title(), KIND[a["status"]])
                with ui.element("div").classes("field f-crit" if a["status"] == "open" else "field f-watch"):
                    ui.label(f"Risk {a['risk']}%").classes("t28 w800 num")
                    ui.label(a["mode_name"] or "cause unclear").classes("t14 w600")
                ui.label(f"Raised {a['created']}").classes("t13 text2")

                async def act(action: str) -> None:
                    await asyncio.to_thread(plant.update_alert, a["id"], action)
                    ui.notify("Alert updated", type=None)
                    dialog.close()
                    grid_area.refresh()
                    counts.refresh()

                with ui.row().classes("gap-2"):
                    if a["status"] == "open":
                        theme.button("Acknowledge", on_click=lambda: act("acknowledge"), kind="soft")
                    if a["status"] != "resolved":
                        theme.button("Mark resolved", on_click=lambda: act("resolve"))
            dialog.open()

        @ui.refreshable
        def counts() -> None:
            allv = plant.alerts_view(None, 200)
            n = {k: sum(1 for a in allv if a["status"] == k) for k in ("open", "acknowledged", "resolved")}
            with ui.element("div").classes("stat-row").style("grid-template-columns:repeat(3, minmax(0,1fr))"):
                theme.stat_tile("Open", n["open"], status="crit", tooltip="New alerts nobody has looked at yet")
                theme.stat_tile("Acknowledged", n["acknowledged"], status="watch", tooltip="Someone is on it")
                theme.stat_tile("Resolved", n["resolved"], status="ok", tooltip="Fixed or dismissed")

        counts()
        theme.segmented(
            FILTERS,
            "active",
            lambda v: (state.update(filter=v), grid_area.refresh()),
            label="Filter alerts by status",
        )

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
            with ui.element("div").classes("field").style("padding:12px"):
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
        ui.timer(10, lambda: (grid_area.refresh(), counts.refresh()))
