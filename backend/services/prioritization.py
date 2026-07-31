"""Advanced module — risk-based maintenance prioritization.

Implements the notebook's section 11 as a service: greedy top-K ranking by
risk score (optimal while every engine costs one identical slot). Unlike the
notebook simulation, no ground-truth RUL exists at serving time, so the cost
comparison uses predicted criticality and must be read as an estimate.
"""

from backend.schemas import (
    FleetPrioritizationRequest,
    FleetPrioritizationResponse,
    FleetSummary,
    RankedEngine,
)
from backend.services.artifacts import get_artifacts
from backend.services.prediction import predict_engine

NOTE = (
    "Cost figures are illustrative assumptions, not verified airline data, and "
    "criticality is judged from predicted RUL — the model's own error directly "
    "affects these numbers. Greedy top-K is only optimal while every engine "
    "costs exactly one identical slot."
)


def risk_score(predicted_rul: float) -> float:
    return 1.0 / (predicted_rul + 1.0)


def prioritize_fleet(request: FleetPrioritizationRequest) -> FleetPrioritizationResponse:
    predictions = [predict_engine(engine) for engine in request.engines]
    predictions.sort(key=lambda p: risk_score(p.predicted_rul), reverse=True)

    slots = min(request.k_slots, len(predictions))
    ranked = [
        RankedEngine(
            rank=position + 1,
            engine_id=prediction.engine_id,
            predicted_rul=prediction.predicted_rul,
            risk_score=round(risk_score(prediction.predicted_rul), 4),
            risk_level=prediction.risk_level,
            selected=position < slots,
        )
        for position, prediction in enumerate(predictions)
    ]

    critical_below = get_artifacts().metadata["risk_thresholds"]["high_below"]
    critical = [r for r in ranked if r.predicted_rul < critical_below]
    covered = [r for r in critical if r.selected]

    cost_no_prioritization = len(critical) * request.cost_unscheduled
    cost_with_prioritization = (
        slots * request.cost_scheduled
        + (len(critical) - len(covered)) * request.cost_unscheduled
    )

    summary = FleetSummary(
        engines_total=len(ranked),
        slots_used=slots,
        predicted_critical=len(critical),
        critical_covered=len(covered),
        cost_no_prioritization=cost_no_prioritization,
        cost_with_prioritization=cost_with_prioritization,
        estimated_savings=cost_no_prioritization - cost_with_prioritization,
        note=NOTE,
    )
    return FleetPrioritizationResponse(ranked=ranked, summary=summary)
