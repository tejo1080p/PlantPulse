"""What-if: move the five sensor sliders and see risk, likely failure type and reasons update live."""

from nicegui import ui

from app.ml.features import MODE_HINTS, SENSOR_LABELS, SENSOR_RANGES, SENSOR_UNITS, SENSORS
from app.services.predictor import get_predictor
from app.ui import theme
from app.ui.common import STATUS_KIND, STATUS_TEXT, pct, reasons_html

PRESETS = {
    "Typical": {
        "type": "M",
        "air_temp_k": 300.0,
        "process_temp_k": 310.0,
        "rpm": 1500,
        "torque_nm": 40.0,
        "tool_wear_min": 100,
    },
    "Worn tool": {
        "type": "M",
        "air_temp_k": 300.0,
        "process_temp_k": 310.0,
        "rpm": 1500,
        "torque_nm": 40.0,
        "tool_wear_min": 215,
    },
    "Poor cooling": {
        "type": "L",
        "air_temp_k": 302.5,
        "process_temp_k": 310.8,
        "rpm": 1300,
        "torque_nm": 55.0,
        "tool_wear_min": 100,
    },
    "Heavy load": {
        "type": "L",
        "air_temp_k": 300.0,
        "process_temp_k": 310.0,
        "rpm": 1400,
        "torque_nm": 68.0,
        "tool_wear_min": 200,
    },
}
STEP = {"air_temp_k": 0.1, "process_temp_k": 0.1, "rpm": 10, "torque_nm": 0.5, "tool_wear_min": 1}


def _gauge(risk: float, threshold: float) -> dict:
    c = theme.chart_colors()
    return {
        "animation": True,
        "animationDurationUpdate": 400,
        "backgroundColor": "transparent",
        "textStyle": {"fontFamily": theme.FONT},
        "series": [
            {
                "type": "gauge",
                "min": 0,
                "max": 100,
                "startAngle": 180,
                "endAngle": 0,
                "radius": "100%",
                "center": ["50%", "72%"],
                "axisLine": {
                    "roundCap": True,
                    "lineStyle": {
                        "width": 22,
                        "color": [
                            [threshold * 0.5, c["ok_fill"]],
                            [threshold, c["watch_fill"]],
                            [1, c["crit_fill"]],
                        ],
                    },
                },
                "pointer": {"width": 5, "length": "62%", "itemStyle": {"color": c["accent"]}},
                "anchor": {"show": True, "size": 12, "itemStyle": {"color": c["accent"]}},
                "axisTick": {"show": False},
                "splitLine": {"show": False},
                "axisLabel": {"show": False},
                "detail": {
                    "valueAnimation": True,
                    "formatter": "{value}%",
                    "color": c["text"],
                    "fontSize": 34,
                    "fontWeight": 800,
                    "offsetCenter": [0, "30%"],
                },
                "data": [{"value": round(risk * 100, 1)}],
            }
        ],
    }


@ui.page("/whatif")
def whatif_page() -> None:
    with theme.page_shell("/whatif", "What-if", "Change the sensor readings and watch the failure risk respond"):
        pred = get_predictor()
        vals = dict(PRESETS["Typical"])
        sliders: dict = {}
        out: dict = {}
        labels: dict = {}
        current = {"risk": 0.0}

        def recompute() -> None:
            p = pred.predict(vals, explain=True)
            current["risk"] = p.risk
            gauge.options.clear()
            gauge.options.update(_gauge(p.risk, pred.threshold))
            gauge.update()
            out["status"].clear()
            with out["status"]:
                theme.pill(f"{STATUS_TEXT[p.status]} · {pct(p.risk, 1)}", STATUS_KIND[p.status])
                ui.label(
                    f"Likely failure: {p.mode_name}" if p.top_mode else "No failure expected from these readings"
                ).classes("t16 w700")
                ui.label(
                    MODE_HINTS[p.top_mode]
                    if p.top_mode
                    else "Readings are within the range the model saw on healthy runs."
                ).classes("t14 text2")
            out["why"].content = reasons_html(p.reasons)

        def set_value(key: str, v) -> None:
            vals[key] = v
            if key in labels:
                labels[key].text = f"{v:g} {SENSOR_UNITS[key]}"
            recompute()

        def load_preset(name: str) -> None:
            vals.update(PRESETS[name])
            type_sel.value = vals["type"]
            for k in SENSORS:
                sliders[k].value = vals[k]
                labels[k].text = f"{vals[k]:g} {SENSOR_UNITS[k]}"
            recompute()

        with ui.element("div").classes("two-col"):
            with ui.element("div").classes("field").style("display:flex; flex-direction:column; gap:12px"):
                theme.section_title("Sensor readings", "Drag a slider or start from a preset")
                with ui.row().classes("gap-2 flex-wrap"):
                    for name in PRESETS:
                        b = ui.element("button").props('type="button"').classes("preset")
                        with b:
                            ui.label(name)
                        b.on("click", lambda _=None, n=name: load_preset(n))
                type_sel = ui.select(
                    {"L": "L (low quality)", "M": "M (medium)", "H": "H (high)"},
                    value=vals["type"],
                    label="Product quality type",
                    on_change=lambda e: set_value("type", e.value),
                ).classes("w-full")
                for k in SENSORS:
                    lo, hi = SENSOR_RANGES[k]
                    with ui.row().classes("w-full justify-between items-center"):
                        ui.label(SENSOR_LABELS[k]).classes("t14 w600")
                        labels[k] = ui.label(f"{vals[k]:g} {SENSOR_UNITS[k]}").classes("t14 num text2")
                    sliders[k] = (
                        ui.slider(
                            min=lo,
                            max=hi,
                            step=STEP[k],
                            value=vals[k],
                            on_change=lambda e, kk=k: set_value(kk, e.value),
                        )
                        .props(f'label aria-label="{SENSOR_LABELS[k]}"')
                        .classes("w-full")
                    )
            with ui.column().classes("gap-4 w-full min-w-0"):
                with ui.element("div").classes("field").style("display:flex; flex-direction:column; gap:8px"):
                    theme.section_title("Failure risk", f"Alert threshold {pct(pred.threshold, 0)} (chosen for recall)")
                    gauge = theme.themed_chart(lambda: _gauge(current["risk"], pred.threshold), height="300px")
                    out["status"] = ui.column().classes("w-full gap-1 items-center text-center")
                with ui.element("div").classes("field").style("display:flex; flex-direction:column; gap:8px"):
                    theme.section_title(
                        "Why", "Risk points each reading adds (rose) or takes off (grey) versus typical"
                    )
                    out["why"] = ui.html("", sanitize=False).classes("w-full")
        recompute()
