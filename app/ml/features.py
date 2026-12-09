"""Feature engineering shared by training and serving, so both always agree."""

import numpy as np
import pandas as pd

SENSORS = ["air_temp_k", "process_temp_k", "rpm", "torque_nm", "tool_wear_min"]
SENSOR_LABELS = {
    "air_temp_k": "Air temperature",
    "process_temp_k": "Process temperature",
    "rpm": "Rotational speed",
    "torque_nm": "Torque",
    "tool_wear_min": "Tool wear",
}
SENSOR_UNITS = {"air_temp_k": "K", "process_temp_k": "K", "rpm": "rpm", "torque_nm": "Nm", "tool_wear_min": "min"}
SENSOR_RANGES = {  # slider limits, taken from the dataset's observed range (rounded out)
    "air_temp_k": (295.0, 305.0),
    "process_temp_k": (305.0, 314.0),
    "rpm": (1100, 2900),
    "torque_nm": (3.0, 77.0),
    "tool_wear_min": (0, 260),
}
FEATURES = [
    "type_code",
    *SENSORS,
    "temp_diff_k",
    "power_w",
    "strain_nm_min",
]
ENGINEERED_LABELS = {
    "type_code": "Quality type",
    "temp_diff_k": "Temperature difference",
    "power_w": "Mechanical power",
    "strain_nm_min": "Strain",
}
TYPE_CODE = {"L": 0, "M": 1, "H": 2}
MODES = ["TWF", "HDF", "PWF", "OSF"]  # RNF is excluded: random failures cannot be predicted from sensors
MODE_NAMES = {
    "TWF": "Tool wear failure",
    "HDF": "Heat dissipation failure",
    "PWF": "Power failure",
    "OSF": "Overstrain failure",
}
MODE_HINTS = {
    "TWF": "Replace or inspect the cutting tool.",
    "HDF": "Check cooling: the process-air temperature gap is small while the machine runs slow.",
    "PWF": "Check the drive: power demand is outside its safe band.",
    "OSF": "Reduce load: torque combined with tool wear is too high for this quality type.",
}


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Expects columns type (L/M/H) plus the five SENSORS. Returns the model matrix."""
    out = pd.DataFrame(index=df.index)
    out["type_code"] = df["type"].map(TYPE_CODE).astype(float)
    for c in SENSORS:
        out[c] = df[c].astype(float)
    out["temp_diff_k"] = out["process_temp_k"] - out["air_temp_k"]
    out["power_w"] = out["torque_nm"] * out["rpm"] * 2 * np.pi / 60.0
    out["strain_nm_min"] = out["torque_nm"] * out["tool_wear_min"]
    return out[FEATURES]


def load_raw(path: str) -> pd.DataFrame:
    d = pd.read_csv(path)
    d = d.rename(
        columns={
            "Product ID": "product_id",
            "Type": "type",
            "Air temperature [K]": "air_temp_k",
            "Process temperature [K]": "process_temp_k",
            "Rotational speed [rpm]": "rpm",
            "Torque [Nm]": "torque_nm",
            "Tool wear [min]": "tool_wear_min",
            "Machine failure": "failure",
        }
    )
    return d
