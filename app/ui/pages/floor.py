"""Plant floor: machine tiles, live alert feed, and a drawer with sensor trends and reasons."""

import asyncio
import time

from nicegui import ui

from app.ml.features import MODE_HINTS, SENSOR_LABELS, SENSOR_UNITS, SENSORS
from app.services import plant
from app.services.fleet import get_fleet
from app.services.predictor import get_predictor
from app.ui import theme
from app.ui.common import STATUS_COLOR, STATUS_KIND, STATUS_TEXT, ago, esc, pct, sparkline_svg

FILTERS = {"all": "All", "critical": "Critical", "watch": "Watch", "ok": "Healthy"}


def _trend_chart(history: list[dict]) -> dict:
    """Five small stacked charts, one per sensor (own units), plus the risk line on top."""
    c = theme.chart_colors()
    n = len(history)
    xs = list(range(n))
    rows = [("risk", "Failure risk", "%")] + [(s, SENSOR_LABELS[s], SENSOR_UNITS[s]) for s in SENSORS]
    grids, x_axes, y_axes, series = [], [], [], []
    h = 100 / len(rows)
    for i, (key, label, unit) in enumerate(rows):
        top = i * h
        grids.append({"left": 56, "right": 12, "top": f"{top + 2:.1f}%", "height": f"{h - 7:.1f}%"})
        x_axes.append({"type": "category", "gridIndex": i, "data": xs, "show": False})
        y_axes.append(
            {
                "type": "value",
                "gridIndex": i,
                "scale": True,
                "name": f"{label} ({unit})",
                "nameLocation": "end",
                "nameTextStyle": {"color": c["text2"], "fontSize": 10, "align": "left"},
                "nameGap": 4,
                "axisLabel": {"color": c["text2"], "fontSize": 10},
                "splitNumber": 2,
                "splitLine": {"lineStyle": {"color": c["border"]}},
            }
        )
        vals = [round(h_["risk"] * 100, 1) if key == "risk" else h_[key] for h_ in history]
        s = {
            "type": "line",
            "xAxisIndex": i,
            "yAxisIndex": i,
            "data": vals,
            "showSymbol": False,
            "lineStyle": {"width": 2, "color": c["accent"] if key == "risk" else c["text2"]},
            "itemStyle": {"color": c["accent"] if key == "risk" else c["text2"]},
        }
        if key == "risk":
            thr = round(get_predictor().threshold * 100, 1)
            s["markLine"] = {
                "silent": True,
                "symbol": "none",
                "lineStyle": {"color": "#EF4444", "type": "dashed"},
                "label": {
                    "formatter": "alert threshold",
                    "color": c["text2"],
                    "fontSize": 10,
                    "position": "insideEndTop",
                },
                "data": [{"yAxis": thr}],
            }
        series.append(s)
    return {
        "animation": False,
        "grid": grids,
        "xAxis": x_axes,
        "yAxis": y_axes,
        "series": series,
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": c["raised"],
            "borderColor": c["border"],
            "textStyle": {"color": c["text"]},
        },
    }


def _why_bars(reasons: list[dict]) -> dict:
    c = theme.chart_colors()
    items = list(reversed(reasons))
    return {
        "animation": False,
        "grid": {"left": 130, "right": 24, "top": 8, "bottom": 28},
        "xAxis": {
            "type": "value",
            "name": "Risk points (percentage points)",
            "nameLocation": "middle",
            "nameGap": 22,
            "nameTextStyle": {"color": c["text2"], "fontSize": 11},
            "axisLabel": {"color": c["text2"]},
            "splitLine": {"lineStyle": {"color": c["border"]}},
        },
        "yAxis": {"type": "category", "data": [r["label"] for r in items], "axisLabel": {"color": c["text"]}},
        "series": [
            {
                "type": "bar",
                "barMaxWidth": 22,
                "data": [
                    {
                        "value": round(r["effect"] * 100, 1),
                        "itemStyle": {"color": "#EF4444" if r["effect"] > 0 else "#64748B"},
                    }
                    for r in items
                ],
                "label": {"show": True, "position": "right", "color": c["text"], "formatter": "{c}"},
            }
        ],
        "tooltip": {
            "trigger": "item",
            "backgroundColor": c["raised"],
            "borderColor": c["border"],
            "textStyle": {"color": c["text"]},
        },
    }


@ui.page("/")
def floor_page() -> None:
    with theme.page_shell("/", "Plant floor", "10 simulated machines scored from live sensor readings"):
        state = {"filter": "all"}
        dialog, body = theme.side_panel()

        def open_machine(m: dict) -> None:
            body.clear()
            history = list(get_fleet().history.get(m["id"], []))
            row = {**(m["reading"] or {}), "type": m["type"]}
            with body:
                with ui.row().classes("items-center justify-between w-full"):
                    with ui.column().classes("gap-0"):
                        ui.label(f"{m['name']} ({m['id']})").classes("t20 w600")
                        ui.label(f"Quality type {m['type']}").classes("t12 text2")
                    theme.pill(f"{STATUS_TEXT[m['status']]} · {pct(m['risk'])}", STATUS_KIND[m["status"]])
                if not row.get("rpm"):
                    theme.empty_state(
                        "No readings yet. The first one arrives within a few seconds.", icon="hourglass_empty"
                    )
                    return
                pred = get_predictor().predict(row, explain=True)
                if pred.top_mode:
                    with ui.column().classes("gap-1"):
                        ui.label(f"Likely failure: {pred.mode_name}").classes("t14 w600")
                        ui.label(MODE_HINTS[pred.top_mode]).classes("t14 text2")
                else:
                    ui.label("No failure expected from the current readings.").classes("t14 text2")
                theme.section_title("Why", "How much each reading pushes the risk up (red) or is typical (grey)")
                theme.themed_chart(lambda r=pred.reasons: _why_bars(r), height="170px")
                theme.section_title("Last readings", f"{len(history)} readings, newest on the right")
                theme.themed_chart(lambda h=history: _trend_chart(h), height="470px")
            dialog.open()

        with ui.row().classes("w-full items-center justify-between gap-3"):
            ui.toggle(FILTERS, value="all", on_change=lambda e: (state.update(filter=e.value), tiles.refresh())).props(
                "no-caps unelevated toggle-color=primary"
            )
            ticker = ui.label("").classes("t12 text2")

        with ui.row().classes("w-full gap-6 items-start no-wrap max-lg:flex-wrap"):
            with ui.column().classes("gap-4").style("flex: 1 1 560px; min-width: 0"):

                @ui.refreshable
                def tiles() -> None:
                    ms = [m for m in plant.machines_view() if state["filter"] in ("all", m["status"])]
                    if not ms:
                        theme.empty_state("No machines match this filter.", icon="filter_alt_off")
                        return
                    with (
                        ui.element("div")
                        .classes("w-full")
                        .style("display:grid; gap:12px; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr))")
                    ):
                        for m in ms:
                            color = STATUS_COLOR[m["status"]]
                            card = (
                                ui.element("div")
                                .classes(f"card tile {'pulse' if m['status'] == 'critical' else ''}")
                                .style(f"padding:14px; cursor:pointer; border-left:4px solid {color}")
                            )
                            card.props(
                                f'tabindex=0 role=button aria-label="{esc(m["name"])}, {STATUS_TEXT[m["status"]]}, risk {pct(m["risk"])}"'
                            )
                            with card:
                                with ui.row().classes("w-full justify-between items-center no-wrap"):
                                    ui.label(m["id"]).classes("t12 text2 num")
                                    ui.label(f"Type {m['type']}").classes("t12 text2")
                                ui.label(m["name"]).classes("t14 w600")
                                with ui.row().classes("w-full items-end justify-between no-wrap"):
                                    ui.label(pct(m["risk"])).classes("t24 w600 num").style(f"color:{color}")
                                    ui.html(sparkline_svg(m["history"], color), sanitize=False)
                                with ui.row().classes("w-full items-center justify-between no-wrap"):
                                    theme.pill(STATUS_TEXT[m["status"]], STATUS_KIND[m["status"]])
                                    ui.label(m["mode_name"] or "No failure expected").classes("t12 text2").style(
                                        "overflow:hidden; text-overflow:ellipsis; white-space:nowrap"
                                    )
                            card.on("click", lambda _=None, mm=m: open_machine(mm))
                            card.on("keydown.enter", lambda _=None, mm=m: open_machine(mm))

                @ui.refreshable
                def stat_row() -> None:
                    s = plant.summary()
                    with ui.row().classes("w-full gap-3 no-wrap max-sm:flex-wrap"):
                        for label, key, tip in (
                            ("Machines", "machines", "Simulated machines on the floor"),
                            ("Critical", "critical", "Risk above the alert threshold"),
                            ("Watch", "watch", "Risk above half the alert threshold"),
                            ("Healthy", "ok", "No action needed"),
                        ):
                            with ui.element("div").style("flex:1 1 0; min-width:120px"):
                                theme.stat_card(label, s[key], tooltip=tip)

                stat_row()
                tiles()
                ui.label(
                    "Readings replay unseen test rows from the dataset every few seconds. About one in ten is drawn from "
                    "real failure rows so the floor is not always green."
                ).classes("t12 text2")

            with ui.column().classes("gap-3").style("flex: 0 1 340px; min-width: 280px; width:100%"):
                theme.section_title("Live alerts", "Newest first. Acknowledge or resolve here or on the Alerts page.")

                @ui.refreshable
                def feed() -> None:
                    items = plant.alerts_view("active", 8)
                    if not items:
                        theme.empty_state(
                            "No active alerts. Machines above the threshold will appear here.", icon="check_circle"
                        )
                        return
                    for a in items:
                        with ui.card().classes("card gap-1 w-full").style("padding:12px"):
                            with ui.row().classes("w-full justify-between items-center no-wrap"):
                                ui.label(f"{a['machine_name']} ({a['machine_id']})").classes("t14 w600")
                                theme.pill(a["status"].title(), "danger" if a["status"] == "open" else "warning")
                            ui.label(f"{pct(a['risk'])} risk · {a['mode_name'] or 'cause unclear'}").classes(
                                "t12 text2"
                            )
                            with ui.row().classes("gap-2"):
                                if a["status"] == "open":
                                    ui.button(
                                        "Acknowledge", on_click=lambda _=None, i=a["id"]: act(i, "acknowledge")
                                    ).props("flat dense no-caps")
                                ui.button("Resolve", on_click=lambda _=None, i=a["id"]: act(i, "resolve")).props(
                                    "flat dense no-caps"
                                )

                async def act(alert_id: int, action: str) -> None:
                    await asyncio.to_thread(plant.update_alert, alert_id, action)
                    ui.notify("Alert updated", type="positive")
                    feed.refresh()

                feed()

        def refresh() -> None:
            tiles.refresh()
            stat_row.refresh()
            feed.refresh()

        def tick_label() -> None:
            lt = get_fleet().last_tick
            ticker.text = f"Last updated {ago(time.time() - lt if lt else None)}"

        ui.timer(get_fleet_interval(), refresh)
        ui.timer(1.0, tick_label)
        tick_label()


def get_fleet_interval() -> float:
    from app.core.config import get_settings

    return get_settings().replay_interval_s
