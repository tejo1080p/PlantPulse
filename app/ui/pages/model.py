"""Model page: what was trained, how it was judged, and why accuracy alone misleads."""

from nicegui import ui

from app.ml.features import ENGINEERED_LABELS, MODE_NAMES, SENSOR_LABELS
from app.services.predictor import load_metrics
from app.ui import theme

NAMES = {**SENSOR_LABELS, **ENGINEERED_LABELS}


def _pr_chart(m: dict) -> dict:
    c = theme.chart_colors()
    series = []
    for name, d in m["models"].items():
        col = c["accent"] if name == m["chosen_model"] else "#94A3B8"
        pts = sorted(zip(d["pr_curve"]["recall"], d["pr_curve"]["precision"], strict=True))
        series.append(
            {
                "name": name,
                "type": "line",
                "showSymbol": False,
                "data": pts,
                "lineStyle": {"width": 2.5 if name == m["chosen_model"] else 1.8, "color": col},
                "itemStyle": {"color": col},
            }
        )
    best = m["models"][m["chosen_model"]]["at_tuned"]
    series.append(
        {
            "name": "Chosen threshold",
            "type": "scatter",
            "symbolSize": 12,
            "data": [[best["recall"], best["precision"]]],
            "itemStyle": {"color": "#EF4444"},
            "z": 10,
        }
    )
    o = theme.base_chart("Recall", "Precision")
    o["xAxis"] = {**o["xAxis"], "type": "value", "min": 0, "max": 1}
    o["xAxis"].pop("data", None)
    o["yAxis"] = {**o["yAxis"], "min": 0, "max": 1}
    o["series"] = series
    o["legend"] = {"show": True, "bottom": 0, "textStyle": {"color": c["text2"]}}
    o["grid"]["bottom"] = 56
    return o


def _confusion(m: dict) -> dict:
    c = theme.chart_colors()
    cf = m["models"][m["chosen_model"]]["at_tuned"]["confusion"]
    data = [[0, 1, cf["tn"]], [1, 1, cf["fp"]], [0, 0, cf["fn"]], [1, 0, cf["tp"]]]
    return {
        "animation": False,
        "grid": {"left": 90, "right": 20, "top": 10, "bottom": 60},
        "xAxis": {
            "type": "category",
            "data": ["Predicted healthy", "Predicted failure"],
            "axisLabel": {"color": c["text"]},
            "splitArea": {"show": True},
        },
        "yAxis": {
            "type": "category",
            "data": ["Failed", "Healthy"],
            "axisLabel": {"color": c["text"]},
            "name": "Actual",
            "nameTextStyle": {"color": c["text2"]},
        },
        "visualMap": {
            "min": 0,
            "max": max(cf.values()),
            "show": False,
            "inRange": {"color": [c["raised"], c["accent"]]},
            "type": "piecewise" if False else "continuous",
            "calculable": False,
        },
        "series": [
            {
                "type": "heatmap",
                "data": data,
                "label": {"show": True, "color": c["text"], "fontSize": 18, "fontWeight": 600},
                "itemStyle": {"borderColor": c["border"], "borderWidth": 1},
            }
        ],
        "tooltip": {"backgroundColor": c["raised"], "borderColor": c["border"], "textStyle": {"color": c["text"]}},
    }


def _importance(m: dict) -> dict:
    c = theme.chart_colors()
    items = list(reversed(m["permutation_importance"][:6]))
    return {
        "animation": False,
        "grid": {"left": 150, "right": 30, "top": 8, "bottom": 36},
        "xAxis": {
            "type": "value",
            "name": "Drop in PR-AUC when shuffled",
            "nameLocation": "middle",
            "nameGap": 24,
            "nameTextStyle": {"color": c["text2"]},
            "axisLabel": {"color": c["text2"]},
            "splitLine": {"lineStyle": {"color": c["border"]}},
        },
        "yAxis": {
            "type": "category",
            "data": [NAMES.get(i["feature"], i["feature"]) for i in items],
            "axisLabel": {"color": c["text"]},
        },
        "series": [
            {
                "type": "bar",
                "barMaxWidth": 20,
                "data": [i["drop_in_pr_auc"] for i in items],
                "itemStyle": {"color": c["accent"]},
                "label": {"show": True, "position": "right", "color": c["text"]},
            }
        ],
    }


@ui.page("/model")
def model_page() -> None:
    with theme.page_shell("/model", "Model", "How the failure model was built and judged on unseen data"):
        m = load_metrics()
        if not m:
            theme.empty_state("Model metrics are not available. Run python -m scripts.train.", icon="query_stats")
            return
        best = m["chosen_model"]
        t = m["models"][best]["at_tuned"]
        with ui.row().classes("w-full gap-3 no-wrap max-sm:flex-wrap"):
            for label, val, sub, tip in (
                ("Recall", t["recall"] * 100, "of real failures caught", "Share of actual failures the model flags"),
                ("Precision", t["precision"] * 100, "of alerts are real", "Share of alerts that were real failures"),
                (
                    "PR-AUC",
                    m["models"][best]["test_pr_auc"],
                    f"vs {m['models']['Logistic Regression']['test_pr_auc']} for Logistic Regression",
                    "Area under the precision-recall curve",
                ),
                (
                    "Test failures",
                    m["test_failures"],
                    f"in {m['n_test']:,} unseen rows ({m['test_failure_rate_pct']}%)",
                    "Only about 3 in 100 rows are failures",
                ),
            ):
                with ui.element("div").style("flex:1 1 0; min-width:150px"):
                    pct = label in ("Recall", "Precision")
                    theme.stat_card(
                        label,
                        val,
                        suffix="%" if pct else "",
                        decimals=1 if pct else (2 if label == "PR-AUC" else 0),
                        sub=sub,
                        tooltip=tip,
                    )

        with ui.card().classes("card w-full gap-2"):
            theme.section_title(
                "Logistic Regression vs Random Forest",
                f"Unseen test rows. {best} was chosen on cross-validation PR-AUC from training data only.",
            )
            rows = []
            for name, d in m["models"].items():
                for label, key in (("threshold 0.5", "at_0.5"), (f"tuned ({d['at_tuned']['threshold']})", "at_tuned")):
                    x = d[key]
                    rows.append(
                        {
                            "model": name,
                            "setting": label,
                            "precision": x["precision"],
                            "recall": x["recall"],
                            "f1": x["f1"],
                            "pr_auc": d["test_pr_auc"],
                            "missed": x["confusion"]["fn"],
                            "false": x["confusion"]["fp"],
                        }
                    )
            cols = [
                {"headerName": "Model", "field": "model", "minWidth": 170},
                {"headerName": "Threshold", "field": "setting"},
                {"headerName": "Precision", "field": "precision", "numeric": True},
                {"headerName": "Recall", "field": "recall", "numeric": True},
                {"headerName": "F1", "field": "f1", "numeric": True},
                {"headerName": "PR-AUC", "field": "pr_auc", "numeric": True},
                {"headerName": "Missed failures", "field": "missed", "numeric": True},
                {"headerName": "False alarms", "field": "false", "numeric": True},
            ]
            [c.update(filter=False) for c in cols]
            theme.aggrid(rows, cols, height="260px", page_size=10)
            ui.label(
                f"Why not accuracy? A model that says every machine is healthy is {m['naive_all_healthy_accuracy'] * 100:.1f}% accurate "
                "and catches nothing. Precision, recall and PR-AUC look at the rare failures."
            ).classes("t14 text2")

        with ui.row().classes("w-full gap-6 no-wrap max-md:flex-wrap"):
            with ui.card().classes("card gap-2").style("flex:1 1 380px; min-width:0"):
                theme.section_title("Precision and recall", "Red dot: the chosen alert threshold")
                theme.themed_chart(lambda: _pr_chart(m), height="340px")
            with ui.card().classes("card gap-2").style("flex:1 1 380px; min-width:0"):
                theme.section_title("Confusion matrix", f"{best} at threshold {t['threshold']}, unseen rows")
                theme.themed_chart(lambda: _confusion(m), height="340px")

        with ui.row().classes("w-full gap-6 no-wrap max-md:flex-wrap"):
            with ui.card().classes("card gap-2").style("flex:1 1 380px; min-width:0"):
                theme.section_title("What the model relies on", "Permutation importance on unseen rows")
                theme.themed_chart(lambda: _importance(m), height="280px")
            with ui.card().classes("card gap-2").style("flex:1 1 380px; min-width:0"):
                theme.section_title(
                    "Failure type",
                    f"Top guess is right for {m['type_top1_accuracy_on_test_failures'] * 100:.1f}% of {m['type_top1_n']} test failures",
                )
                rows = [
                    {
                        "mode": f"{k} · {MODE_NAMES[k]}",
                        "n": v["test_positives"],
                        "pr": v["pr_auc"],
                        "rec": v["recall_at_0.3"],
                        "prec": v["precision_at_0.3"],
                    }
                    for k, v in m["type_model"].items()
                ]
                cols = [
                    {"headerName": "Failure type", "field": "mode", "minWidth": 200},
                    {"headerName": "Test cases", "field": "n", "numeric": True},
                    {"headerName": "PR-AUC", "field": "pr", "numeric": True},
                    {"headerName": "Recall @0.3", "field": "rec", "numeric": True},
                    {"headerName": "Precision @0.3", "field": "prec", "numeric": True},
                ]
                [c.update(filter=False) for c in cols]
                theme.aggrid(rows, cols, height="230px", page_size=10)
                ui.label(
                    "Random failures (RNF) are left out: they happen by chance, so no sensor can predict them."
                ).classes("t12 text2")
