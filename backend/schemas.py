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


class ExplainabilityResponse(BaseModel):
    method: str
    note: str
    top_features: list[FeatureImportance]


class FleetPrioritizationRequest(BaseModel):
    engines: list[EngineData] = Field(min_length=1)
    k_slots: int = Field(default=5, ge=1,
                         description="Maintenance slots available this cycle")
    cost_scheduled: float = Field(default=10_000, gt=0,
                                  description="Cost of one planned maintenance")
    cost_unscheduled: float = Field(default=50_000, gt=0,
                                    description="Cost of one unplanned failure")

    @field_validator("engines")
    @classmethod
    def engine_ids_must_be_unique(cls, engines: list[EngineData]) -> list[EngineData]:
        ids = [e.engine_id for e in engines]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate engine_id values in fleet")
        return engines


class RankedEngine(BaseModel):
    rank: int
    engine_id: int | str
    predicted_rul: float
    risk_score: float
    risk_level: Literal["High", "Medium", "Low"]
    selected: bool


class FleetSummary(BaseModel):
    engines_total: int
    slots_used: int
    predicted_critical: int
    critical_covered: int
    cost_no_prioritization: float
    cost_with_prioritization: float
    estimated_savings: float
    note: str


class FleetPrioritizationResponse(BaseModel):
    ranked: list[RankedEngine]
    summary: FleetSummary


class HealthResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    status: Literal["ok"]
    model_name: str
