import pandas as pd

from backend.schemas import CycleReading
from backend.services.artifacts import get_artifacts


def build_scaled_feature_row(cycles: list[CycleReading]) -> pd.DataFrame:
    """Reproduce the notebook pipeline on recent cycles of one engine.

    Sorts by time, computes per-sensor rolling mean/std over the same window
    used in training, keeps the latest cycle as the engine's current state,
    and scales with the train-fitted scaler.
    """
    artifacts = get_artifacts()
    meta = artifacts.metadata

    df = pd.DataFrame([c.model_dump() for c in cycles]).sort_values("time_in_cycles")
    window = meta["roll_window"]
    for sensor in meta["keep_sensors"]:
        rolling = df[sensor].rolling(window, min_periods=1)
        df[f"{sensor}_rmean"] = rolling.mean()
        df[f"{sensor}_rstd"] = rolling.std().fillna(0)

    latest = df.iloc[[-1]][meta["feature_cols"]]
    scaled = artifacts.scaler.transform(latest)
    return pd.DataFrame(scaled, columns=meta["feature_cols"])
