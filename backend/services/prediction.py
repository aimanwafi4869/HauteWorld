from backend.schemas import EngineData, PredictionResponse
from backend.services.artifacts import get_artifacts
from backend.services.preprocessing import build_scaled_feature_row

RECOMMENDATIONS = {
    "High": "Prioritise this engine for inspection.",
    "Medium": "Schedule a closer check soon.",
    "Low": "No immediate action needed.",
}


def rul_to_risk(rul: float, thresholds: dict[str, int]) -> str:
    if rul < thresholds["high_below"]:
        return "High"
    if rul < thresholds["medium_below"]:
        return "Medium"
    return "Low"


def predict_engine(engine: EngineData) -> PredictionResponse:
    artifacts = get_artifacts()
    meta = artifacts.metadata

    features = build_scaled_feature_row(engine.cycles)
    raw_prediction = float(artifacts.model.predict(features)[0])
    predicted_rul = max(0.0, min(raw_prediction, float(meta["rul_clip"])))
    risk = rul_to_risk(predicted_rul, meta["risk_thresholds"])

    return PredictionResponse(
        engine_id=engine.engine_id,
        predicted_rul=round(predicted_rul, 1),
        risk_level=risk,
        recommendation=RECOMMENDATIONS[risk],
        cycles_received=len(engine.cycles),
        full_rolling_window=len(engine.cycles) >= meta["roll_window"],
        model_name=meta["model_name"],
    )
