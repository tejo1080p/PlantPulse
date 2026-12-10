"""PlantPulse design: Nordic pastel.

A calm monitoring tool. Status is carried by soft pastel colour fields (no borders, no alarm red), a slim icon rail on the
left, a segmented control in the header, machine lanes by type and a right-hand alerts column. Critical tiles breathe
gently instead of flashing.
"""

from __future__ import annotations

import html as _html
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from nicegui import app, context, ui

TOKENS = {
    "light": {
        "bg": "#EEF2F6",
        "surface": "#FFFFFF",
        "soft": "#E3E9F0",
        "text": "#1F2A37",
        "text2": "#5B6B7C",
        "accent": "#5B7A99",
        "accent_text": "#3F5C7A",
        "on_accent": "#FFFFFF",
        "ok_fill": "#DDEFE3",
        "ok_text": "#2F6B45",
        "watch_fill": "#FBEBD5",
        "watch_text": "#8A5A12",
        "crit_fill": "#F8DADA",
        "crit_text": "#9B2C2C",
        "bar_pos": "#E3A0A0",
        "bar_neg": "#BCC8D4",
        "grid": "#E1E7EE",
        "shadow": "0 1px 2px rgba(31,42,55,0.06)",
    },
    "dark": {
        "bg": "#141A21",
        "surface": "#1C242E",
        "soft": "#242F3B",
        "text": "#E6ECF2",
        "text2": "#9AA8B8",
        "accent": "#8FB0D1",
        "accent_text": "#8FB0D1",
        "on_accent": "#141A21",
        "ok_fill": "#1E3A2A",
        "ok_text": "#9BD8B1",
        "watch_fill": "#3D2E17",
        "watch_text": "#F0C98A",
        "crit_fill": "#432124",
        "crit_text": "#F4A6A6",
        "bar_pos": "#C27676",
        "bar_neg": "#4A5A6C",
        "grid": "#2A3542",
        "shadow": "0 1px 2px rgba(0,0,0,0.3)",
    },
}
FONT_URL = "https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap"
FONT = "Manrope, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"


@dataclass
class NavItem:
    path: str
    label: str
    icon: str


@dataclass
class ProductConfig:
    name: str
    nav: list[NavItem]
    github_url: str
    guide_url: str
    about_problem: str
    about_mermaid: str
    about_stack: list[str]
    last_tick: Callable[[], float | None] = lambda: None  # epoch seconds of the latest reading
    about_results: list[tuple[str, str]] = field(default_factory=list)  # (label, value)


_CFG: ProductConfig | None = None


def configure(cfg: ProductConfig) -> None:
    global _CFG
    _CFG = cfg


def cfg() -> ProductConfig:
    assert _CFG is not None, "call theme.configure() at startup"
    return _CFG


CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="__FONT_URL__" rel="stylesheet">
<style>
:root { __LIGHT__ --sans:__FONT__; --r:16px; }
body.body--dark { __DARK__ }
html, body { background:var(--bg) !important; color:var(--text); font-family:var(--sans); font-size:15px; -webkit-font-smoothing:antialiased; }
.q-page, .q-layout, .nicegui-content { background:var(--bg); }
.nicegui-content { max-width:1400px; margin:0 auto; width:100%; padding:20px 24px 40px 80px; gap:18px; align-items:stretch; }
@media (max-width:759px) { .nicegui-content { padding:14px 14px 40px; gap:14px; } }
.num { font-variant-numeric:tabular-nums; font-feature-settings:'tnum'; }
.text2 { color:var(--text2); } .text1 { color:var(--text); } .accent-text { color:var(--accent-text); }
.t11 { font-size:11px; } .t12 { font-size:12px; } .t13 { font-size:13px; } .t14 { font-size:14px; } .t16 { font-size:16px; }
.t18 { font-size:18px; } .t22 { font-size:22px; line-height:1.2; } .t28 { font-size:28px; line-height:1.1; } .t36 { font-size:36px; line-height:1.05; }
.w500 { font-weight:500; } .w600 { font-weight:600; } .w700 { font-weight:700; } .w800 { font-weight:800; }
.eyebrow { font-size:11px; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:var(--text2); }

/* icon rail */
.rail { position:fixed; left:0; top:0; bottom:0; width:56px; background:var(--surface); box-shadow:var(--shadow); z-index:3000; display:flex; flex-direction:column;
  align-items:center; padding:12px 0; gap:6px; }
.rail-logo { width:36px; height:36px; border-radius:12px; background:var(--accent); color:var(--on-accent); display:flex; align-items:center; justify-content:center; margin-bottom:10px; text-decoration:none; }
.rail-link { width:40px; height:40px; border-radius:12px; display:flex; align-items:center; justify-content:center; color:var(--text2); text-decoration:none; transition:background 200ms, color 200ms; }
.rail-link:hover { background:var(--soft); color:var(--text); }
.rail-link.active { background:var(--soft); color:var(--accent-text); }
.rail-spacer { flex:1; }
@media (max-width:759px) { .rail { display:none; } }

/* header: wordmark, segmented control, last updated */
.q-header { background:var(--bg) !important; color:var(--text); box-shadow:none !important; border:0; }
.hdr { max-width:1400px; margin:0 auto; width:100%; padding:14px 24px 6px 80px; display:flex; align-items:center; gap:18px; flex-wrap:wrap; }
@media (max-width:759px) { .hdr { padding:10px 14px 4px; gap:10px; } }
.wordmark { font-weight:800; font-size:19px; letter-spacing:-0.01em; color:var(--text); display:flex; align-items:center; gap:8px; text-decoration:none; }
.wordmark .dot { width:10px; height:10px; border-radius:50%; background:var(--accent); }
.seg { display:inline-flex; background:var(--soft); border-radius:14px; padding:4px; gap:2px; max-width:100%; overflow-x:auto; scrollbar-width:none; }
.seg::-webkit-scrollbar { display:none; }
.seg a, .seg button { border:0; background:transparent; color:var(--text2); font-family:var(--sans); font-weight:600; font-size:14px; padding:8px 16px; border-radius:11px;
  text-decoration:none; white-space:nowrap; cursor:pointer; min-height:36px; display:inline-flex; align-items:center; transition:background 200ms, color 200ms; }
.seg a:hover, .seg button:hover { color:var(--text); }
.seg a.on, .seg button.on { background:var(--surface); color:var(--text); box-shadow:var(--shadow); }
.hdr-right { margin-left:auto; display:flex; align-items:center; gap:6px; }
@media (max-width:759px) { .seg-main { order:3; width:100%; } .hdr-right { margin-left:auto; } }
.updated { font-size:13px; color:var(--text2); display:flex; align-items:center; gap:7px; white-space:nowrap; }
.updated i { width:8px; height:8px; border-radius:50%; background:var(--ok-text); display:inline-block; animation:breathe 2s ease-in-out infinite; }
.icon-btn { width:40px; height:40px; min-height:40px !important; padding:0 !important; border-radius:12px; color:var(--text) !important; }
.icon-btn:hover { background:var(--soft) !important; }
.page-head { display:flex; align-items:flex-end; justify-content:space-between; gap:14px; flex-wrap:wrap; }

/* fields (pastel surfaces, no borders) */
.field { width:100%; box-sizing:border-box; background:var(--surface); border-radius:var(--r); padding:20px; box-shadow:var(--shadow); min-width:0; color:var(--text); }
.q-card.field { box-shadow:var(--shadow); }
.f-ok { background:var(--ok-fill); color:var(--ok-text); }
.f-watch { background:var(--watch-fill); color:var(--watch-text); }
.f-crit { background:var(--crit-fill); color:var(--crit-text); }
.rise { animation:rise 220ms ease-out both; }
@keyframes rise { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:none; } }

/* machine lanes and tiles */
.lane { width:100%; background:var(--soft); border-radius:20px; padding:14px; display:grid; grid-template-columns:96px 1fr; gap:14px; align-items:stretch; }
@media (max-width:759px) { .lane { grid-template-columns:1fr; gap:10px; padding:12px; } .lane-tiles { grid-template-columns:repeat(2, minmax(0,1fr)); gap:8px; } .tile .trisk { font-size:28px; } }
.lane-label { display:flex; flex-direction:column; justify-content:center; gap:2px; padding-left:6px; }
.lane-label .big { font-size:30px; font-weight:800; color:var(--text); line-height:1; }
@media (max-width:759px) { .lane-label { flex-direction:row; align-items:baseline; gap:10px; padding-left:2px; } .lane-label .big { font-size:24px; } }
.lane-tiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(176px, 1fr)); gap:10px; }
.tile { border-radius:var(--r); padding:14px 14px 12px; cursor:pointer; display:flex; flex-direction:column; gap:4px; min-width:0;
  transition:background-color 250ms ease, color 250ms ease, transform 150ms ease; box-shadow:var(--shadow); }
.tile:hover { transform:translateY(-2px); }
.tile.s-ok { background:var(--ok-fill); color:var(--ok-text); }
.tile.s-watch { background:var(--watch-fill); color:var(--watch-text); }
.tile.s-critical { background:var(--crit-fill); color:var(--crit-text); animation:breathe 2s ease-in-out infinite; }
.tile .tname { font-weight:700; font-size:14px; }
.tile .tid { font-size:12px; opacity:.85; }
.tile .trisk { font-size:32px; font-weight:800; line-height:1.05; font-variant-numeric:tabular-nums; letter-spacing:-0.02em; }
.tile .tmode { font-size:12px; font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.tile svg { display:block; width:100%; height:30px; margin:2px 0; }
@keyframes breathe { 0%,100% { opacity:1; } 50% { opacity:.85; } }
.tile.hide { display:none; }

/* floor layout */
.floor-grid { display:grid; grid-template-columns:minmax(0,1fr) 320px; gap:18px; align-items:start; width:100%; }
@media (max-width:1099px) { .floor-grid { grid-template-columns:minmax(0,1fr); } }
.stat-row { display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:12px; width:100%; }
@media (max-width:759px) { .stat-row { grid-template-columns:repeat(2, minmax(0,1fr)); } }
.two-col { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:18px; width:100%; align-items:start; }
@media (max-width:899px) { .two-col { grid-template-columns:minmax(0,1fr); } }

@media (max-width:759px) { .hint { display:none; } .stat-row .field { padding:12px 14px !important; } .stat-row .eyebrow { font-size:10px; letter-spacing:0.04em; } .stat-row .t36 { font-size:28px; } }

/* alerts column */
.alerts-col { background:var(--surface); border-radius:20px; padding:16px; box-shadow:var(--shadow); display:flex; flex-direction:column; gap:10px; min-width:0; }
.alert { border-radius:14px; padding:12px 14px; display:flex; flex-direction:column; gap:4px; }
.alert.f-crit, .alert.f-watch { }
.alert .aname { font-weight:700; font-size:14px; }
.alert .asub { font-size:12px; }
.alert .acts { display:flex; gap:6px; margin-top:4px; }
.alert .q-btn { min-height:32px; padding:0 12px; font-size:13px; }

/* status pills */
.pill { display:inline-flex; align-items:center; gap:6px; padding:3px 11px; border-radius:999px; font-size:12px; font-weight:700; line-height:20px; white-space:nowrap; }
.pill-success { background:var(--ok-fill); color:var(--ok-text); }
.pill-warning { background:var(--watch-fill); color:var(--watch-text); }
.pill-danger { background:var(--crit-fill); color:var(--crit-text); }
.pill-neutral { background:var(--soft); color:var(--text2); }
.pill-accent { background:var(--soft); color:var(--accent-text); }

/* buttons and inputs */
.q-btn { border-radius:12px; text-transform:none; font-weight:700; letter-spacing:0; min-height:40px; padding:0 18px; font-size:14px; }
.q-btn.btn-primary { background:var(--accent-text) !important; color:var(--on-accent) !important; }
.q-btn.btn-primary:hover { filter:brightness(1.08); }
.q-btn.btn-soft { background:var(--soft) !important; color:var(--text) !important; }
.q-btn.btn-soft:hover { filter:brightness(0.97); }
.q-btn.btn-soft.on { background:var(--accent-text) !important; color:var(--on-accent) !important; }
.q-btn.btn-ghost { color:var(--accent-text) !important; }
.q-btn.btn-ghost:hover { background:var(--soft) !important; }
.q-btn.btn-white { background:rgba(255,255,255,.55) !important; color:inherit !important; }
body.body--dark .q-btn.btn-white { background:rgba(255,255,255,.1) !important; }
.q-field--outlined .q-field__control { border-radius:12px; }
.q-field--outlined .q-field__control:before { border-color:transparent; background:var(--soft); }
.q-field__control, .q-field__native, .q-field__label, .q-field__marginal, .q-select__dropdown-icon { color:var(--text) !important; }
.q-field__label { color:var(--text2) !important; }
:focus-visible { outline:3px solid var(--accent) !important; outline-offset:2px; }
.q-menu, .q-dialog__inner > .q-card { background:var(--surface); color:var(--text); border-radius:20px; box-shadow:0 12px 40px rgba(31,42,55,.18); }
.q-tooltip { background:var(--text); color:var(--bg); border-radius:10px; font-size:12px; }
.q-notification { border-radius:14px; }
.q-slider__track { background:var(--soft) !important; opacity:1 !important; }
.q-slider__track-container { height:6px; border-radius:6px; }
.q-slider__selection { background:var(--accent) !important; }
.q-slider__thumb { color:var(--accent-text) !important; }
.q-slider__text { color:var(--on-accent) !important; }
.q-slider__pin { color:var(--accent-text) !important; }

/* what-if */
.preset { border:0; background:var(--soft); color:var(--text); border-radius:999px; padding:7px 14px; font-weight:600; font-size:13px; font-family:var(--sans); cursor:pointer; transition:background 200ms; }
.preset:hover { background:color-mix(in srgb, var(--accent) 22%, var(--soft)); }
.reason { display:grid; grid-template-columns:130px 1fr 54px; gap:10px; align-items:center; font-size:13px; padding:4px 0; }
.reason .track { background:var(--soft); border-radius:999px; height:12px; overflow:hidden; }
.reason .fill { height:100%; border-radius:999px; background:var(--bar-pos); transition:width 400ms ease; }
.reason .fill.neg { background:var(--bar-neg); }
.reason .val { text-align:right; font-weight:700; font-variant-numeric:tabular-nums; }

/* priorities */
.prio { display:grid; grid-template-columns:34px minmax(150px, 1.2fr) 2fr 130px; gap:14px; align-items:center; padding:12px 14px; border-radius:14px; background:var(--soft); }
@media (max-width:759px) { .prio { grid-template-columns:28px 1fr 100px; } .prio .pbar { grid-column:1 / -1; order:5; } }
.prio .rk { font-weight:800; color:var(--text2); font-size:15px; }
.prio .pbar { background:var(--surface); border-radius:999px; height:12px; overflow:hidden; }
.prio .pfill { height:100%; border-radius:999px; background:var(--accent); transition:width 400ms ease; }
.prio .pv { text-align:right; font-weight:800; font-variant-numeric:tabular-nums; }
.lanechip { display:inline-block; min-width:22px; text-align:center; font-size:12px; font-weight:700; padding:1px 8px; border-radius:999px; background:var(--surface); color:var(--text2); margin-left:8px; }

.shimmer { border-radius:14px; background:linear-gradient(90deg, var(--soft) 25%, var(--surface) 37%, var(--soft) 63%); background-size:400% 100%; animation:shimmer 1.4s ease-in-out infinite; }
@keyframes shimmer { 0% { background-position:100% 50%; } 100% { background-position:0 50%; } }

/* aggrid */
.ag-theme-quartz, .ag-theme-quartz-dark { --ag-font-family:__FONT__; --ag-font-size:14px; --ag-background-color:var(--surface); --ag-foreground-color:var(--text);
  --ag-header-background-color:var(--surface); --ag-header-foreground-color:var(--text2); --ag-border-color:transparent; --ag-row-border-color:var(--soft);
  --ag-odd-row-background-color:var(--surface); --ag-row-hover-color:var(--soft); --ag-wrapper-border-radius:12px; --ag-secondary-foreground-color:var(--text2);
  --ag-input-focus-border-color:var(--accent); --ag-header-height:42px; --ag-row-height:42px; }
.ag-root-wrapper { background:var(--surface) !important; border:0 !important; color:var(--text); }
.ag-header, .ag-paging-panel, .ag-row, .ag-cell { background:var(--surface); color:var(--text); border-color:var(--soft) !important; }
.ag-header-row, .ag-header-viewport, .ag-header-container, .ag-header-cell { background:var(--surface) !important; }
.ag-header-cell-text { color:var(--text2); font-weight:700; font-size:12px; text-transform:uppercase; letter-spacing:0.05em; }
.ag-row-hover .ag-cell { background:var(--soft); }
.ag-right-aligned-cell, .ag-cell.num { font-variant-numeric:tabular-nums; }
.ag-cell { cursor:default; } .clickable-rows .ag-cell { cursor:pointer; }
.ag-header-cell-filter-button { opacity:0; transition:opacity 150ms; } .ag-header-cell:hover .ag-header-cell-filter-button { opacity:1; }
.nicegui-markdown { color:var(--text); }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration:0.01ms !important; animation-iteration-count:1 !important; transition-duration:0.01ms !important; }
  .tile.s-critical { animation:none; }
}
</style>
"""


def _css() -> str:
    def block(mode: str) -> str:
        pairs = {k.replace("_", "-"): v for k, v in TOKENS[mode].items()}
        return " ".join(f"--{k}:{v};" for k, v in pairs.items())

    return (
        CSS.replace("__FONT_URL__", FONT_URL)
        .replace("__FONT__", FONT)
        .replace("__LIGHT__", block("light"))
        .replace("__DARK__", block("dark"))
    )


def is_dark() -> bool:
    try:
        return bool(app.storage.user.get("dark", False))
    except RuntimeError:
        return False


# ---------- themed charts: rebuilt when the theme toggles
def _charts() -> list[tuple[Any, Callable[[], dict]]]:
    return context.client.__dict__.setdefault("_themed_charts", [])


def chart_colors() -> dict[str, str]:
    return dict(TOKENS["dark" if is_dark() else "light"])


def base_chart(x_name: str = "", y_name: str = "") -> dict:
    c = chart_colors()
    axis = {
        "axisLine": {"lineStyle": {"color": c["grid"]}},
        "axisTick": {"show": False},
        "axisLabel": {"color": c["text2"], "fontSize": 12},
        "splitLine": {"lineStyle": {"color": c["grid"]}},
        "nameTextStyle": {"color": c["text2"]},
    }
    return {
        "backgroundColor": "transparent",
        "textStyle": {"fontFamily": FONT, "color": c["text"]},
        "color": [c["accent"]],
        "grid": {"left": 12, "right": 16, "top": 32, "bottom": 40, "containLabel": True},
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": c["surface"],
            "borderWidth": 0,
            "textStyle": {"color": c["text"], "fontSize": 13},
            "extraCssText": "border-radius:12px; box-shadow:0 4px 18px rgba(31,42,55,.15);",
        },
        "legend": {"textStyle": {"color": c["text2"]}, "top": 0, "right": 0},
        "xAxis": {
            "type": "category",
            "name": x_name,
            "nameLocation": "middle",
            "nameGap": 28,
            **axis,
            "splitLine": {"show": False},
        },
        "yAxis": {"type": "value", "name": y_name, **axis},
    }


def themed_chart(build: Callable[[], dict], height: str = "320px") -> Any:
    chart = ui.echart(build()).classes("w-full").style(f"height: {height}")
    _charts().append((chart, build))
    return chart


def _apply_dark(dark: bool) -> None:
    app.storage.user["dark"] = dark
    context.client.__dict__["_dark_mode"].set_value(dark)
    for chart, build in list(_charts()):
        try:
            chart.options.clear()
            chart.options.update(build())
            chart.update()
        except Exception:
            pass


# ---------- components
def button(label: str = "", *args: Any, kind: str = "primary", **kwargs: Any) -> ui.button:
    """Buttons without Quasar brand colours; `kind` is primary, soft, ghost or white."""
    kwargs.setdefault("color", None)
    return ui.button(label, *args, **kwargs).props("unelevated no-caps").classes(f"btn-{kind}")


def marker_html(text: str, kind: str = "neutral") -> str:
    return f'<span class="pill pill-{kind}">{_html.escape(str(text))}</span>'


def pill(text: str, kind: str = "neutral") -> ui.html:
    return ui.html(marker_html(text, kind), sanitize=False)


pill_html = marker_html


def segmented(options: dict[str, str], value: str, on_change: Callable[[str], None], label: str = "") -> ui.element:
    """A segmented control made of buttons; the selected one is raised on a soft track."""
    btns: dict[str, ui.element] = {}
    box = ui.element("div").classes("seg").props(f'role="group" aria-label="{_html.escape(label)}"')

    def pick(key: str) -> None:
        for k, b in btns.items():
            b.classes(add="on") if k == key else b.classes(remove="on")
            b.props(f'aria-pressed="{"true" if k == key else "false"}"')
        on_change(key)

    with box:
        for key, text in options.items():
            b = ui.element("button").props(f'type="button" aria-pressed="{"true" if key == value else "false"}"')
            if key == value:
                b.classes("on")
            with b:
                ui.label(text)
            b.on("click", lambda _=None, k=key: pick(k))
            btns[key] = b
    return box


def stat_tile(
    label: str, value: float | str | None, *, status: str = "", sub: str = "", tooltip: str = ""
) -> ui.element:
    """A pastel field with a label and a large tabular number. `status` is ok, watch, crit or empty."""
    with ui.element("div").classes(f"field rise {'f-' + status if status else ''}").style("padding:16px 18px") as el:
        with ui.row().classes("items-center gap-2 no-wrap"):
            ui.label(label).classes("eyebrow").style("color:inherit; opacity:.85")
            if tooltip:
                ui.icon("info", size="16px").classes("hint").tooltip(tooltip).props(f'aria-label="{tooltip}"').style(
                    "opacity:.7"
                )
        if value is None:
            shown = "n/a"
        elif isinstance(value, str):
            shown = value
        else:
            shown = f"{value:,.0f}"
        ui.label(shown).classes("t36 w800 num")
        if sub:
            ui.label(sub).classes("t13").style("opacity:.85")
    return el


def skeleton(height: int = 120, rows: int = 1) -> ui.column:
    with ui.column().classes("w-full gap-2") as col:
        for _ in range(rows):
            ui.element("div").classes("shimmer w-full").style(f"height: {height}px")
    return col


def empty_state(
    message: str, action_label: str | None = None, on_action: Callable | None = None, icon: str = "inbox"
) -> ui.column:
    with ui.column().classes("w-full items-center gap-3 py-8 text-center") as col:
        ui.icon(icon, size="40px").classes("text2")
        ui.label(message).classes("t14 text2").style("max-width:420px")
        if action_label and on_action:
            button(action_label, on_click=on_action, kind="soft")
    return col


def error_state(message: str, on_retry: Callable | None = None) -> ui.column:
    with ui.column().classes("w-full items-center gap-3 py-8 text-center") as col:
        ui.icon("cloud_off", size="40px").classes("text2")
        ui.label(message).classes("t14 text2").style("max-width:420px")
        if on_retry:
            button("Try again", on_click=on_retry, kind="soft")
    return col


def section_title(title: str, subtitle: str = "") -> None:
    with ui.column().classes("gap-0"):
        ui.label(title).classes("t18 w700")
        if subtitle:
            ui.label(subtitle).classes("t13 text2")


def aggrid(
    rows: list[dict],
    columns: list[dict],
    *,
    height: str = "420px",
    html_cols: list[int] | None = None,
    on_row_click: Callable | None = None,
    page_size: int = 20,
) -> Any:
    for c in columns:
        c.setdefault("sortable", True)
        c.setdefault("filter", True)
        c.setdefault("resizable", True)
        if c.pop("numeric", False):
            c["headerClass"] = "ag-right-aligned-header"
            c["cellClass"] = ["ag-right-aligned-cell", "num"]
            c.setdefault("filter", "agNumberColumnFilter")
    paged = len(rows) > page_size
    options: dict[str, Any] = {
        "columnDefs": columns,
        "rowData": rows,
        "animateRows": False,
        "defaultColDef": {"minWidth": 90, "flex": 1},
    }
    if paged:
        options |= {
            "pagination": True,
            "paginationPageSize": page_size,
            "paginationPageSizeSelector": [10, 20, 50, 100],
        }
    else:
        options["domLayout"] = "autoHeight"
    grid = ui.aggrid(
        options,
        html_columns=html_cols or [],
        theme="quartz",
    ).classes("w-full" + (" clickable-rows" if on_row_click else ""))
    grid.style(f"height: {height}" if paged else "height: auto")
    if on_row_click:
        grid.on("cellClicked", lambda e: on_row_click(e.args.get("data", {})))
    return grid


def side_panel() -> tuple[ui.dialog, ui.column]:
    """A right-hand drawer (Quasar dialog anchored right)."""
    dialog = ui.dialog().props('position="right"')
    with (
        dialog,
        ui.card()
        .classes("field side-panel gap-4")
        .style("width:min(520px,100vw); height:100vh; border-radius:20px 0 0 20px; overflow:auto"),
    ):
        body = ui.column().classes("w-full gap-4")
    return dialog, body


# ---------- app shell
def _about_dialog() -> ui.dialog:
    c = cfg()
    with ui.dialog() as dialog, ui.card().classes("field p-6 gap-4").style("width: min(760px, 96vw); max-width: 96vw"):
        with ui.row().classes("w-full items-center justify-between no-wrap"):
            ui.label(f"About {c.name}").classes("t22 w800")
            button(icon="close", on_click=dialog.close, kind="ghost").props("round aria-label=Close").classes(
                "icon-btn"
            )
        ui.label(c.about_problem).classes("t16 text1").style("line-height: 1.6")
        ui.label("Architecture").classes("eyebrow")
        ui.mermaid(c.about_mermaid).classes("w-full")
        ui.label("Tech stack").classes("eyebrow")
        with ui.row().classes("gap-2"):
            for s in c.about_stack:
                pill(s, "accent")
        if c.about_results:
            ui.label("Measured results").classes("eyebrow")
            with ui.row().classes("gap-8 w-full"):
                for label, value in c.about_results:
                    with ui.column().classes("gap-0"):
                        ui.label(value).classes("t28 w800 num")
                        ui.label(label).classes("t13 text2")
        with ui.row().classes("gap-3"):
            button(
                "View on GitHub", icon="code", on_click=lambda: ui.navigate.to(c.github_url, new_tab=True), kind="soft"
            )
            button(
                "Read the guide",
                icon="menu_book",
                on_click=lambda: ui.navigate.to(c.guide_url, new_tab=True),
                kind="ghost",
            )
    return dialog


def ago(seconds: float | None) -> str:
    if seconds is None:
        return "waiting for the first reading"
    s = int(max(seconds, 0))
    return f"{s} s ago" if s < 120 else f"{s // 60} min ago"


@contextmanager
def page_shell(active: str, title: str, description: str) -> Iterator[None]:
    import time

    c = cfg()
    ui.add_head_html(_css())
    ui.colors(
        primary="var(--accent-text)",
        positive="var(--ok-text)",
        negative="var(--crit-text)",
        warning="var(--watch-text)",
    )
    dark = is_dark()
    context.client.__dict__["_dark_mode"] = ui.dark_mode(dark)
    ui.page_title(f"{title} · {c.name}")
    about = _about_dialog()

    with ui.element("nav").classes("rail no-print").props('aria-label="Sections"'):
        with ui.link(target="/").classes("rail-logo").props('aria-label="PlantPulse home"'):
            ui.icon("monitor_heart", size="22px")
        for item in c.nav:
            link = ui.link(target=item.path).classes("rail-link" + (" active" if item.path == active else ""))
            link.props(f'aria-label="{item.label}"' + (' aria-current="page"' if item.path == active else ""))
            with link:
                ui.icon(item.icon, size="22px")
            link.tooltip(item.label)
        ui.element("div").classes("rail-spacer")
        ui.button(icon="code", on_click=lambda: ui.navigate.to(c.github_url, new_tab=True)).props(
            'flat round aria-label="Open GitHub repository"'
        ).classes("rail-link").tooltip("GitHub repository")

    with ui.header(fixed=False).classes("q-pa-none"), ui.element("div").classes("hdr"):
        with ui.link(target="/").classes("wordmark").props('aria-label="PlantPulse home"'):
            ui.element("span").classes("dot")
            ui.label(c.name)
        with ui.element("nav").classes("seg seg-main").props('aria-label="Pages"'):
            for item in c.nav:
                a = ui.link(item.label, item.path).classes("on" if item.path == active else "")
                if item.path == active:
                    a.props('aria-current="page"')
        with ui.element("div").classes("hdr-right"):
            with ui.element("div").classes("updated gt-xs").props('aria-live="off"'):
                ui.element("i")
                ticker = ui.label("")
            toggle = (
                button(icon="light_mode" if dark else "dark_mode", kind="ghost")
                .props('round aria-label="Switch between light and dark theme"')
                .classes("icon-btn")
            )

            def flip() -> None:
                new = not is_dark()
                _apply_dark(new)
                toggle.props(f"icon={'light_mode' if new else 'dark_mode'}")

            toggle.on_click(flip)
            button(icon="info", on_click=about.open, kind="ghost").props(
                'round aria-label="About this project"'
            ).classes("icon-btn").tooltip("About this project")

    def tick() -> None:
        lt = c.last_tick()
        ticker.text = f"Last updated {ago(time.time() - lt if lt else None)}"

    ui.timer(1.0, tick)
    tick()

    with ui.element("div").classes("page-head"):
        with ui.column().classes("gap-0"):
            ui.label(title).classes("t28 w800").props("role=heading aria-level=1")
            ui.label(description).classes("t14 text2")
    yield
