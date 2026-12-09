import math

import pandas as pd

from app.ml.features import FEATURES, add_features


def _row(**kw):
    base = {
        "type": "M",
        "air_temp_k": 300.0,
        "process_temp_k": 310.0,
        "rpm": 1500.0,
        "torque_nm": 40.0,
        "tool_wear_min": 100.0,
    }
    base.update(kw)
    return pd.DataFrame([base])


def test_engineered_features_follow_physics():
    x = add_features(_row()).iloc[0]
    assert x["temp_diff_k"] == 10.0
    assert math.isclose(x["power_w"], 40 * 1500 * 2 * math.pi / 60)
    assert x["strain_nm_min"] == 4000.0


def test_type_is_encoded_in_order():
    codes = [add_features(_row(type=t)).iloc[0]["type_code"] for t in "LMH"]
    assert codes == [0.0, 1.0, 2.0]


def test_columns_match_training_order():
    assert list(add_features(_row()).columns) == FEATURES
