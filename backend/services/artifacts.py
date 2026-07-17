import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"


@dataclass(frozen=True)
class Artifacts:
    model: Any
    scaler: Any
    metadata: dict[str, Any]


@lru_cache(maxsize=1)
def get_artifacts() -> Artifacts:
    """Load the exported model, scaler and metadata once and cache them."""
    required = ["model.pkl", "scaler.pkl", "model_metadata.json"]
    missing = [name for name in required if not (MODELS_DIR / name).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing artifacts in {MODELS_DIR}: {missing}. "
            "Run the 'Model Export' section of the notebook to generate them."
        )
    metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text())
    return Artifacts(
        model=joblib.load(MODELS_DIR / "model.pkl"),
        scaler=joblib.load(MODELS_DIR / "scaler.pkl"),
        metadata=metadata,
    )
