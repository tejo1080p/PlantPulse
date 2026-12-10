"""Plant floor: machines in lanes by type, a live alerts column, and a drawer with sensor trends and reasons."""

import asyncio

from nicegui import ui

from app.core.config import get_settings
from app.ml.features import MODE_HINTS, SENSOR_LABELS, SENSOR_UNITS, SENSORS
from app.services import plant
from app.services.fleet import get_fleet
from app.services.predictor import get_predictor
from app.ui import theme
from app.ui.common import STATUS_KIND, STATUS_TEXT, esc, pct, reasons_html, sparkline_svg

FILTERS = {"all": "All", "critical": "Critical", "watch": "Watch", "ok": "Healthy"}
LANES = {"L": "Low quality", "M": "Medium quality", "H": "High quality"}
STATS = (
    ("machines", "Machines", "", "Simulated machines on the floor"),
    ("critical", "Critical", "crit", "Risk above the alert threshold"),
    ("watch", "Watch", "watch", "Risk above half the alert threshold"),
    ("ok", "Healthy", "ok", "No action needed"),
)


def _trend_chart(history: list[dict]) -> dict:
    """Six small stacked charts: the risk line on top, then one per sensor (own units)."""
    c = theme.chart_colors()
    xs = list(range(len(history)))
    rows = [("risk", "Failure risk", "%")] + [(s, SENSOR_LABELS[s], SENSOR_UNITS[s]) for s in SENSORS]
    grids, x_axes, y_axes, series = [], [], [], []
    h = 100 / len(rows)
    for i, (key, label, unit) in enumerate(rows):
        grids.append({"left": 56, "right": 12, "top": f"{i * h + 2:.1f}%", "height": f"{h - 7:.1f}%"})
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
                "splitLine": {"lineStyle": {"color": c["grid"]}},
            }
        )
        vals = [round(h_["risk"] * 100, 1) if key == "risk" else h_[key] for h_ in history]
        col = c["accent"] if key == "risk" else c["text2"]
        s = {
            "type": "line",
            "xAxisIndex": i,
            "yAxisIndex": i,
            "data": vals,
            "showSymbol": False,
            "smooth": True,
            "lineStyle": {"width": 2.2, "color": col},
            "itemStyle": {"color": col},
        }
        if key == "risk":
            s["markLine"] = {
                "silent": True,
                "symbol": "none",
                "lineStyle": {"color": c["crit_text"], "type": "dashed", "opacity": 0.7},
                "label": {
                    "formatter": "alert threshold",
                    "color": c["text2"],
                    "fontSize": 10,
                    "position": "insideEndTop",
                },
                "data": [{"yAxis": round(get_predictor().threshold * 100, 1)}],
            }
        series.append(s)
    return {
        "animation": False,
        "backgroundColor": "transparent",
        "textStyle": {"fontFamily": theme.FONT},
        "grid": grids,
        "xAxis": x_axes,
        "yAxis": y_axes,
        "series": series,
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": c["surface"],
            "borderWidth": 0,
            "textStyle": {"color": c["text"]},
        },
    }


@ui.page("/")
def floor_page() -> None:
    with theme.page_shell("/", "Plant floor", "10 simulated machines scored from live sensor readings"):
        state = {"filter": "all"}
        latest: dict[str, dict] = {}
        widgets: dict[str, dict] = {}
        lanes: dict[str, ui.element] = {}
        stat_vals: dict[str, ui.label] = {}
        dialog, body = theme.side_panel()

        def open_machine(mid: str) -> None:
            m = latest.get(mid)
            if not m:
                return
            body.clear()
            history = list(get_fleet().history.get(m["id"], []))
            row = {**(m["reading"] or {}), "type": m["type"]}
            with body:
                with ui.row().classes("items-start justify-between w-full no-wrap"):
                    with ui.column().classes("gap-0"):
                        ui.label(f"{m['name']} ({m['id']})").classes("t22 w800")
                        ui.label(f"Quality type {m['type']}").classes("t13 text2")
                    theme.button(icon="close", on_click=dialog.close, kind="ghost").props(
                        "round aria-label=Close"
                    ).classes("icon-btn")
                theme.pill(f"{STATUS_TEXT[m['status']]} · {pct(m['risk'])}", STATUS_KIND[m["status"]])
                if not row.get("rpm"):
                    theme.empty_state(
                        "No readings yet. The first one arrives within a few seconds.", icon="hourglass_empty"
                    )
                    dialog.open()
                    return
                pred = get_predictor().predict(row, explain=True)
                with ui.element("div").classes(
                    f"field f-{'crit' if m['status'] == 'critical' else 'watch' if m['status'] == 'watch' else 'ok'}"
                ):
                    if pred.top_mode:
                        ui.label(f"Likely failure: {pred.mode_name}").classes("t16 w700")
                        ui.label(MODE_HINTS[pred.top_mode]).classes("t14")
                    else:
                        ui.label("No failure expected from the current readings.").classes("t14 w600")
                theme.section_title(
                    "Why", "Risk points each reading adds (rose) or takes off (grey) versus a typical value"
                )
                ui.html(reasons_html(pred.reasons), sanitize=False).classes("w-full")
                theme.section_title("Last readings", f"{len(history)} readings, newest on the right")
                theme.themed_chart(lambda h=history: _trend_chart(h), height="470px")
            dialog.open()

        # ---- stats
        with ui.element("div").classes("stat-row"):
            for key, label, status, tip in STATS:
                with (
                    ui.element("div")
                    .classes(f"field rise {'f-' + status if status else ''}")
                    .style("padding:16px 18px")
                ):
                    with ui.row().classes("items-center gap-2 no-wrap"):
                        ui.label(label).classes("eyebrow").style("color:inherit; opacity:.85")
                        ui.icon("info", size="16px").classes("hint").tooltip(tip).props(f'aria-label="{tip}"').style(
                            "opacity:.7"
                        )
                    stat_vals[key] = ui.label("–").classes("t36 w800 num")

        with ui.row().classes("w-full items-center justify-between gap-3"):

            def set_filter(v: str) -> None:
                state["filter"] = v
                apply_filter()

            theme.segmented(FILTERS, "all", set_filter, label="Filter machines by status")
            ui.label("Tap a machine for its reasons and sensor trends").classes("t13 text2 gt-xs")

        with ui.element("div").classes("floor-grid"):
            lanes_box = ui.column().classes("w-full gap-3 min-w-0")
            with lanes_box:
                theme.skeleton(110, 3)
            with ui.element("div").classes("alerts-col"):
                with ui.row().classes("items-center justify-between no-wrap"):
                    theme.section_title("Live alerts", "Newest first")
                feed_box = ui.column().classes("w-full gap-2")

        ui.label(
            "Readings replay unseen test rows from the dataset every few seconds. About one in ten is drawn from "
            "real failure rows so the floor is not always green."
        ).classes("t12 text2")

        def apply_filter() -> None:
            seen = {t: False for t in lanes}
            for mid, w in widgets.items():
                m = latest.get(mid)
                show = bool(m) and state["filter"] in ("all", m["status"])
                w["el"].classes(remove="hide") if show else w["el"].classes(add="hide")
                if show:
                    seen[w["type"]] = True
            for t, lane in lanes.items():
                lane.set_visibility(seen[t])

        def build(ms: list[dict]) -> None:
            widgets.clear()
            lanes.clear()
            lanes_box.clear()
            with lanes_box:
                for t in ("L", "M", "H"):
                    group = [m for m in ms if m["type"] == t]
                    if not group:
                        continue
                    with ui.element("div").classes("lane") as lane:
                        with ui.element("div").classes("lane-label"):
                            ui.label(t).classes("big")
                            ui.label(f"{LANES[t]} · {len(group)} machines").classes("t12 text2 w600")
                        with ui.element("div").classes("lane-tiles"):
                            for m in group:
                                el = ui.element("div").classes("tile s-ok").props("tabindex=0 role=button")
                                with el:
                                    with ui.row().classes("w-full justify-between items-baseline no-wrap"):
                                        ui.label(m["name"]).classes("tname")
                                        ui.label(m["id"]).classes("tid num")
                                    risk = ui.label("").classes("trisk")
                                    spark = ui.html("", sanitize=False)
                                    mode = ui.label("").classes("tmode")
                                el.on("click", lambda _=None, i=m["id"]: open_machine(i))
                                el.on("keydown.enter", lambda _=None, i=m["id"]: open_machine(i))
                                widgets[m["id"]] = {"el": el, "risk": risk, "spark": spark, "mode": mode, "type": t}
                    lanes[t] = lane

        def update_tiles(ms: list[dict]) -> None:
            latest.clear()
            latest.update({m["id"]: m for m in ms})
            if set(widgets) != set(latest):
                build(ms)
            for m in ms:
                w = widgets[m["id"]]
                w["el"].classes(replace=f"tile s-{m['status']}")
                w["el"].props(
                    f'tabindex=0 role=button aria-label="{esc(m["name"])}, {STATUS_TEXT[m["status"]]}, risk {pct(m["risk"])}"'
                )
                w["risk"].text = pct(m["risk"])
                w["spark"].content = sparkline_svg(m["history"], "currentColor")
                w["mode"].text = m["mode_name"] or "No failure expected"
            apply_filter()

        feed_sig: list = [None]

        def update_feed() -> None:
            items = plant.alerts_view("active", 8)
            sig = [(a["id"], a["status"]) for a in items]
            if sig == feed_sig[0]:
                return
            feed_sig[0] = sig
            feed_box.clear()
            with feed_box:
                if not items:
                    theme.empty_state(
                        "No active alerts. Machines above the threshold will appear here.", icon="check_circle"
                    )
                    return
                for a in items:
                    with ui.element("div").classes(f"alert f-{'crit' if a['status'] == 'open' else 'watch'}"):
                        with ui.row().classes("w-full justify-between items-center no-wrap"):
                            ui.label(f"{a['machine_name']}").classes("aname")
                            ui.label(a["machine_id"]).classes("t12 num").style("opacity:.85")
                        ui.label(f"{pct(a['risk'])} risk · {a['mode_name'] or 'cause unclear'}").classes("asub")
                        with ui.element("div").classes("acts"):
                            if a["status"] == "open":
                                theme.button(
                                    "Acknowledge",
                                    on_click=lambda _=None, i=a["id"]: act(i, "acknowledge"),
                                    kind="white",
                                )
                            theme.button("Resolve", on_click=lambda _=None, i=a["id"]: act(i, "resolve"), kind="white")

        async def act(alert_id: int, action: str) -> None:
            await asyncio.to_thread(plant.update_alert, alert_id, action)
            ui.notify("Alert updated", type=None)
            feed_sig[0] = None
            update_feed()

        failed = {"on": False}

        async def refresh() -> None:
            try:
                ms = await asyncio.to_thread(plant.machines_view)
            except Exception:
                if not failed["on"]:
                    failed["on"] = True
                    lanes_box.clear()
                    widgets.clear()
                    with lanes_box:
                        theme.error_state("The machines could not be loaded. Retrying every few seconds.")
                return
            failed["on"] = False
            if not ms:
                if widgets or not getattr(refresh, "empty", False):
                    lanes_box.clear()
                    widgets.clear()
                    refresh.empty = True
                    with lanes_box:
                        theme.empty_state("Waiting for the first readings to arrive.", icon="hourglass_empty")
                return
            refresh.empty = False
            update_tiles(ms)
            counts = {k: sum(1 for m in ms if m["status"] == k) for k in ("critical", "watch", "ok")}
            stat_vals["machines"].text = str(len(ms))
            for k in ("critical", "watch", "ok"):
                stat_vals[k].text = str(counts[k])
            update_feed()

        ui.timer(get_settings().replay_interval_s, refresh)
        ui.timer(0.2, refresh, once=True)
