"""PlantPulse product config. Numbers come from eval/outputs/metrics.json."""

from app.core.config import get_settings
from app.services.predictor import load_metrics
from app.ui.theme import NavItem, ProductConfig

MERMAID = """flowchart LR
  D[UCI AI4I 2020<br/>10,000 machine runs] --> F[Feature engineering<br/>temp gap, power, strain]
  F --> M[Random Forest<br/>failure + failure type]
  M --> T[Tuned threshold<br/>recall first]
  R[Live replay<br/>held-out rows] --> S[Scoring]
  M --> S
  S --> P[(Neon Postgres<br/>machines, alerts)]
  P --> U[Plant floor, alerts,<br/>what-if, priorities]
"""


def _last_tick() -> float | None:
    from app.services.fleet import get_fleet

    return get_fleet().last_tick


def product_config() -> ProductConfig:
    s = get_settings()
    m = load_metrics()
    results = []
    if m:
        best = m["chosen_model"]
        t = m["models"][best]["at_tuned"]
        lr = m["models"]["Logistic Regression"]
        results = [
            ("Failure recall on unseen data", f"{t['recall'] * 100:.1f}%"),
            ("Failure precision on unseen data", f"{t['precision'] * 100:.1f}%"),
            (
                "PR-AUC, Random Forest vs Logistic Regression",
                f"{m['models'][best]['test_pr_auc']:.2f} vs {lr['test_pr_auc']:.2f}",
            ),
        ]
    return ProductConfig(
        name="PlantPulse",
        nav=[
            NavItem("/", "Floor", "grid_view"),
            NavItem("/alerts", "Alerts", "notifications_none"),
            NavItem("/priorities", "Priorities", "format_list_numbered"),
            NavItem("/whatif", "What-if", "tune"),
            NavItem("/model", "Model", "query_stats"),
        ],
        last_tick=_last_tick,
        github_url=s.github_url,
        guide_url=s.guide_url,
        about_problem=(
            "An unplanned breakdown stops the line. Maintenance teams want to know which machine is likely to fail soon, "
            "what kind of failure to expect, and what to fix first. PlantPulse scores every machine from its sensor "
            "readings, explains the reasons, raises alerts and ranks the work by risk times downtime cost."
        ),
        about_mermaid=MERMAID,
        about_stack=[
            "Python 3.12",
            "FastAPI",
            "NiceGUI",
            "scikit-learn",
            "pandas",
            "Neon Postgres",
            "SQLAlchemy",
            "ECharts",
            "AG Grid",
            "Docker",
            "Render",
        ],
        about_results=results,
    )
