from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Query

from backend.schemas import (
    CycleReading,
    EngineData,
    ExplainabilityResponse,
    FleetPrioritizationRequest,
    FleetPrioritizationResponse,
    HealthResponse,
    ModelInfo,
    PredictionResponse,
)
from backend.services.artifacts import get_artifacts
from backend.services.explainability import global_feature_importances
from backend.services.prediction import predict_engine
from backend.services.prioritization import prioritize_fleet


def verify_schema_matches_metadata() -> None:
    """Fail startup if the exported model expects different sensors than the API accepts."""
    schema_sensors = {f for f in CycleReading.model_fields if f.startswith("sensor_")}
    exported_sensors = set(get_artifacts().metadata["keep_sensors"])
    if schema_sensors != exported_sensors:
        raise RuntimeError(
            f"Schema sensors {sorted(schema_sensors)} do not match exported "
            f"keep_sensors {sorted(exported_sensors)}. Update backend/schemas.py "
            "after re-exporting the model."
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    verify_schema_matches_metadata()
    yield


app = FastAPI(
    title="Engine RUL Prediction API",
    description="Explainable Remaining Useful Life prediction for aircraft engines "
    "(NASA C-MAPSS FD001). Serves the pipeline exported from the modeling notebook.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", model_name=get_artifacts().metadata["model_name"])


@app.get("/model/info", response_model=ModelInfo)
def model_info() -> ModelInfo:
    meta = get_artifacts().metadata
    return ModelInfo(
        model_name=meta["model_name"],
        model_class=meta["model_class"],
        exported_at=meta["exported_at"],
        validation_metrics=meta["validation_metrics"],
        keep_sensors=meta["keep_sensors"],
        feature_count=len(meta["feature_cols"]),
        roll_window=meta["roll_window"],
        rul_clip=meta["rul_clip"],
        risk_thresholds=meta["risk_thresholds"],
    )

@app.post("/predict", response_model=PredictionResponse)
def predict(engine: EngineData) -> PredictionResponse:
    return predict_engine(engine)


@app.post("/predict/batch", response_model=list[PredictionResponse])
def predict_batch(engines: list[EngineData]) -> list[PredictionResponse]:
    return [predict_engine(engine) for engine in engines]


@app.post("/prioritize", response_model=FleetPrioritizationResponse)
def prioritize(request: FleetPrioritizationRequest) -> FleetPrioritizationResponse:
    return prioritize_fleet(request)


@app.get("/explainability/importance", response_model=ExplainabilityResponse)
def feature_importance(
    top_n: int = Query(default=10, ge=1, le=24),
) -> ExplainabilityResponse:
    return global_feature_importances(top_n)
