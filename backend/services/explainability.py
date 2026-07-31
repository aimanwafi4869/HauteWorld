import numpy as np

from backend.schemas import ExplainabilityResponse, FeatureImportance
from backend.services.artifacts import get_artifacts

NOTE = (
    "A high bar means the model leaned heavily on that column during training — "
    "not that the column causes failure. The real test is whether the sensor has "
    "a plausible physical degradation story (see the notebook, section 9)."
)


def global_feature_importances(top_n: int = 10) -> ExplainabilityResponse:
    """Rank features by the exported model's own importance measure.

    Tree-based models expose feature_importances_; linear models fall back to
    absolute coefficients (comparable because features are scaled).
    """
    artifacts = get_artifacts()
    model = artifacts.model
    model_name = artifacts.metadata["model_name"]

    if hasattr(model, "feature_importances_"):
        values = model.feature_importances_
        method = f"Built-in feature importance ({model_name})"
    elif hasattr(model, "coef_"):
        values = np.abs(np.ravel(model.coef_))
        method = f"Absolute coefficients on scaled features ({model_name})"
    else:
        return ExplainabilityResponse(
            method=f"Not available for {model_name}", note=NOTE, top_features=[]
        )

    pairs = zip(artifacts.metadata["feature_cols"], values, strict=True)
    ranked = sorted(pairs, key=lambda p: p[1], reverse=True)[:top_n]
    return ExplainabilityResponse(
        method=method,
        note=NOTE,
        top_features=[
            FeatureImportance(feature=name, importance=float(value))
            for name, value in ranked
        ],
    )
