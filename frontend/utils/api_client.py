import os
from typing import Any

import requests

BASE_URL = os.getenv("RUL_API_URL", "http://127.0.0.1:8000")
TIMEOUT_SECONDS = 15


class ApiError(RuntimeError):
    """Backend unreachable or returned an error response."""


def _request(method: str, path: str, **kwargs: Any) -> Any:
    try:
        response = requests.request(
            method, f"{BASE_URL}{path}", timeout=TIMEOUT_SECONDS, **kwargs
        )
    except requests.ConnectionError as exc:
        raise ApiError(
            f"Backend unreachable at {BASE_URL} — start it with: "
            "uv run uvicorn backend.main:app"
        ) from exc
    except requests.Timeout as exc:
        raise ApiError(f"Backend timed out after {TIMEOUT_SECONDS}s") from exc

    if response.status_code == 422:
        raise ApiError(f"Backend rejected the input: {response.json()['detail']}")
    if not response.ok:
        raise ApiError(f"Backend error {response.status_code}: {response.text[:300]}")
    return response.json()


def health() -> dict[str, Any]:
    return _request("GET", "/health")


def model_info() -> dict[str, Any]:
    return _request("GET", "/model/info")


def predict(engine: dict[str, Any]) -> dict[str, Any]:
    return _request("POST", "/predict", json=engine)


def predict_batch(engines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return _request("POST", "/predict/batch", json=engines)


def feature_importance(top_n: int = 10) -> dict[str, Any]:
    return _request("GET", "/explainability/importance", params={"top_n": top_n})


def prioritize(request: dict[str, Any]) -> dict[str, Any]:
    return _request("POST", "/prioritize", json=request)
