"""Small helpers shared by the PlantPulse pages."""

import html

STATUS_KIND = {"ok": "success", "watch": "warning", "critical": "danger"}
STATUS_TEXT = {"ok": "Healthy", "watch": "Watch", "critical": "Critical"}


def sparkline_svg(values: list[float], color: str = "currentColor", width: int = 120, height: int = 28) -> str:
    """A tiny inline line chart of recent risk (0 to 1)."""
    if len(values) < 2:
        return f'<svg viewBox="0 0 {width} {height}" aria-hidden="true"></svg>'
    top = max(max(values), 0.5)
    step = width / (len(values) - 1)
    pts = " ".join(f"{i * step:.1f},{height - 2 - (v / top) * (height - 4):.1f}" for i, v in enumerate(values))
    return (
        f'<svg viewBox="0 0 {width} {height}" preserveAspectRatio="none" aria-hidden="true">'
        f'<polyline fill="none" stroke="{color}" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round" points="{pts}"/></svg>'
    )


def esc(x: object) -> str:
    return html.escape(str(x))


def pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f}%"


def reasons_html(reasons: list[dict], limit: int = 6) -> str:
    """Soft horizontal bars: how many risk points each reading adds (rose) or takes off (grey) versus a typical value."""
    items = sorted(reasons, key=lambda r: -abs(r["effect"]))[:limit]
    if not items:
        return '<div class="t13 text2">No readings to explain yet.</div>'
    top = max(abs(r["effect"]) for r in items) or 1.0
    rows = []
    for r in items:
        w = max(abs(r["effect"]) / top * 100, 3)
        cls = "fill" if r["effect"] > 0 else "fill neg"
        rows.append(
            f'<div class="reason"><span>{esc(r["label"])}</span>'
            f'<span class="track"><span class="{cls}" style="display:block;width:{w:.0f}%"></span></span>'
            f'<span class="val">{r["effect"] * 100:+.1f}</span></div>'
        )
    return "".join(rows)
