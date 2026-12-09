"""Small helpers shared by the PlantPulse pages."""

import html

STATUS_KIND = {"ok": "success", "watch": "warning", "critical": "danger"}
STATUS_TEXT = {"ok": "Healthy", "watch": "Watch", "critical": "Critical"}
STATUS_COLOR = {"ok": "#22C55E", "watch": "#F59E0B", "critical": "#EF4444"}


def sparkline_svg(values: list[float], color: str, width: int = 120, height: int = 28) -> str:
    """A tiny inline line chart of recent risk (0 to 1)."""
    if len(values) < 2:
        return f'<svg width="{width}" height="{height}" aria-hidden="true"></svg>'
    top = max(max(values), 0.5)
    step = width / (len(values) - 1)
    pts = " ".join(f"{i * step:.1f},{height - 2 - (v / top) * (height - 4):.1f}" for i, v in enumerate(values))
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" aria-hidden="true">'
        f'<polyline fill="none" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" points="{pts}"/></svg>'
    )


def esc(x: object) -> str:
    return html.escape(str(x))


def pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f}%"


def ago(seconds: float | None) -> str:
    if seconds is None:
        return "waiting for first reading"
    s = int(max(seconds, 0))
    return f"{s} s ago" if s < 120 else f"{s // 60} min ago"
