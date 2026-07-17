from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CycleReading(BaseModel):
    """One cycle of raw sensor data for an engine.

    Sensor fields match the informative sensors selected in the notebook
    (metadata `keep_sensors`) — consistency is verified at startup.
    """

    time_in_cycles: int = Field(ge=1)
    op_setting_1: float
    op_setting_2: float
    op_setting_3: float
    sensor_02: float
    sensor_04: float
    sensor_07: float
    sensor_11: float
    sensor_12: float
    sensor_15: float
    sensor_21: float


class EngineData(BaseModel):
    engine_id: int | str
    cycles: list[CycleReading] = Field(
        min_length=1,
        description="Recent consecutive cycles, oldest to newest. "
        "Provide at least the rolling window (8) for full accuracy.",
    )

    @field_validator("cycles")
    @classmethod
    def cycles_must_have_unique_times(
        cls, cycles: list[CycleReading]
    ) -> list[CycleReading]:
        times = [c.time_in_cycles for c in cycles]
        if len(set(times)) != len(times):
            raise ValueError("duplicate time_in_cycles values in cycles")
        return cycles


class PredictionResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    engine_id: int | str
    predicted_rul: float = Field(description="Predicted remaining useful life in cycles")
    risk_level: Literal["High", "Medium", "Low"]
    recommendation: str
    cycles_received: int
    full_rolling_window: bool = Field(
        description="False when fewer cycles than the rolling window were provided; "
        "the prediction is still valid but less smoothed."
    )
    model_name: str


class ModelInfo(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    model_name: str
    model_class: str
    exported_at: str
    validation_metrics: dict[str, float]
    keep_sensors: list[str]
    feature_count: int
    roll_window: int
    rul_clip: int
    risk_thresholds: dict[str, int]


class FeatureImportance(BaseModel):
    feature: str
    importance: float


class HealthResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    status: Literal["ok"]
    model_name: str
