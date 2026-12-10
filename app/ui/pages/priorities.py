"""Maintenance priorities: risk x expected downtime x cost per hour, with the formula and assumptions shown."""

from nicegui import ui

from app.services import plant
from app.services.priorities import COST_PER_HOUR_INR, DOWNTIME_HOURS, FORMULA
from app.ui import theme
from app.ui.common import esc, pct


@ui.page("/priorities")
def priorities_page() -> None:
    with theme.page_shell("/priorities", "Priorities", "What to fix first, ranked by expected cost of failure"):
        with ui.element("div").classes("two-col"):
            with ui.element("div").classes("field").style("display:flex; flex-direction:column; gap:10px"):
                theme.section_title(
                    "How the ranking works", "Assumptions, not measured values: replace them with your plant's numbers"
                )
                ui.label(FORMULA).classes("t16 w700 num")
                ui.label(
                    "Expected cost of failure = chance of failing × hours the line would stop × cost of each hour."
                ).classes("t13 text2")
            with ui.element("div").classes("field").style("display:flex; gap:32px; flex-wrap:wrap"):
                with ui.column().classes("gap-1"):
                    ui.label("Downtime hours by failure type").classes("eyebrow")
                    for k, v in DOWNTIME_HOURS.items():
                        ui.label(f"{k}: {v:g} h").classes("t14 num")
                with ui.column().classes("gap-1"):
                    ui.label("Cost per hour by quality type").classes("eyebrow")
                    for k, v in COST_PER_HOUR_INR.items():
                        ui.label(f"{k}: ₹{v:,}").classes("t14 num")

        with ui.element("div").classes("field").style("display:flex; flex-direction:column; gap:10px"):
            theme.section_title("Priority list", "Updates as new readings arrive. The bar shows the expected cost.")

            @ui.refreshable
            def listing() -> None:
                items = plant.priority_view()
                if not items:
                    theme.empty_state("Waiting for the first readings to rank machines.", icon="hourglass_empty")
                    return
                top = max(p["priority_inr"] for p in items) or 1.0
                for i, p in enumerate(items, 1):
                    w = max(p["priority_inr"] / top * 100, 2)
                    ui.html(
                        f'<div class="prio"><span class="rk num">{i}</span>'
                        f'<span><b>{esc(p["name"])}</b> <span class="lanechip">{esc(p["type"])}</span><br>'
                        f'<span class="t12 text2">{pct(p["risk"], 1)} risk · {esc(p["mode"] or "no failure type")} · '
                        f"{p['expected_hours']:g} h · ₹{p['cost_per_hour_inr']:,}/h</span></span>"
                        f'<span class="pbar"><span class="pfill" style="display:block;width:{w:.0f}%"></span></span>'
                        f'<span class="pv">₹{int(p["priority_inr"]):,}</span></div>',
                        sanitize=False,
                    ).classes("w-full")

            listing()
            ui.timer(8, listing.refresh)
