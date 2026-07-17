from backend.schemas import FeatureImportance
from backend.services.artifacts import get_artifacts


def global_feature_importances(top_n: int = 10) -> list[FeatureImportance]:
    """Built-in importances of the exported model, largest first."""
    artifacts = get_artifacts()
    pairs = zip(
        artifacts.metadata["feature_cols"],
        artifacts.model.feature_importances_,
        strict=True,
    )
    ranked = sorted(pairs, key=lambda p: p[1], reverse=True)[:top_n]
    return [
        FeatureImportance(feature=name, importance=float(value))
        for name, value in ranked
    ]
