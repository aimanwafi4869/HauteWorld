# Explainable Engine Health and RUL Prediction Platform

ESILV x ALICE ML Workshop, Track B. Predicts the Remaining Useful Life (RUL) of
aircraft engines from raw sensor telemetry (NASA C-MAPSS FD001) and turns the
predictions into maintenance decision support: risk levels, explanations, and
risk-based fleet prioritization.

The system has three connected components:

1. A notebook that covers exploration, preprocessing, modeling, evaluation,
   explainability and model export (`session2_TrackB_with_Advanced_Module.ipynb`).
2. A FastAPI backend that loads the exported artifacts and serves the full
   prediction pipeline, including the same rolling-window feature engineering
   used in training.
3. A modular Streamlit dashboard that talks to the backend only.

## Repository structure

```
.
|-- session2_TrackB_with_Advanced_Module.ipynb   # full modeling workflow
|-- backend/
|   |-- main.py                # FastAPI app and endpoints
|   |-- schemas.py             # Pydantic request/response models
|   |-- services/
|       |-- artifacts.py       # loads model, scaler and metadata once
|       |-- preprocessing.py   # reproduces the notebook feature pipeline
|       |-- prediction.py      # RUL prediction, risk level, recommendation
|       |-- explainability.py  # global feature importances
|       |-- prioritization.py  # advanced module: fleet prioritization
|-- frontend/
|   |-- app.py                 # dashboard entry point
|   |-- pages/                 # Engine Diagnostics, Telemetry Analysis, Fleet Prioritization
|   |-- components/            # shared theme and UI panels
|   |-- utils/api_client.py    # all backend calls go through here
|-- models/                    # exported model.pkl, scaler.pkl, model_metadata.json
|-- data/sample_test/          # ready-made JSON payloads for testing the API
|-- CMAPSSData/                # raw dataset, not committed (see below)
|-- requirements.txt           # pinned, exported from uv.lock
```

## Setup

Requires Python 3.13.

With [uv](https://docs.astral.sh/uv/) (recommended, this is what the project uses):

```bash
uv sync
```

Or with plain pip:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Dataset

The raw NASA C-MAPSS dataset is not committed. Download the "Turbofan Engine
Degradation Simulation" dataset from the NASA Prognostics Center of Excellence
data repository (https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)
or from the Kaggle mirror ("NASA CMAPSS", search for turbofan engine degradation).

Extract it so the text files sit directly under `CMAPSSData/`:

```
CMAPSSData/
|-- train_FD001.txt
|-- test_FD001.txt
|-- RUL_FD001.txt
|-- ...
```

Only FD001 is used. The dataset is only needed to re-run the notebook; the
backend and dashboard work with the committed artifacts in `models/`.

## Running the app

Start the backend first, from the repository root:

```bash
uv run uvicorn backend.main:app --port 8000
```

Interactive API docs: http://127.0.0.1:8000/docs

Then, in a second terminal, start the dashboard:

```bash
uv run streamlit run frontend/app.py
```

The dashboard connects to the backend at http://127.0.0.1:8000 and will tell
you on the home page if the backend is not reachable.

### Quick API test without the dashboard

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d @data/sample_test/sample_request_near_failure.json

curl -X POST http://127.0.0.1:8000/prioritize \
  -H "Content-Type: application/json" \
  -d @data/sample_test/sample_fleet.json
```

## API overview

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Liveness check plus the name of the loaded model |
| `/model/info` | GET | Exported model metadata: metrics, features, thresholds |
| `/predict` | POST | RUL prediction for one engine from raw sensor cycles |
| `/predict/batch` | POST | Same, for several engines in one call |
| `/explainability/importance` | GET | Global feature importances of the loaded model |
| `/prioritize` | POST | Advanced module: ranks a fleet and estimates cost impact |

The backend accepts raw sensor readings (a list of recent cycles per engine)
and reproduces the notebook's rolling-window feature engineering server side,
so clients never need to compute engineered features themselves. Send at least
8 cycles (the training window) for full accuracy; fewer works, and the response
flags it via `full_rolling_window: false`. Invalid input (missing fields,
duplicate cycle times, empty fleets) returns a 422 with a clear message. At
startup the API verifies that the exported model's expected sensors match the
request schema and refuses to start on a mismatch.

## Model

- Data: C-MAPSS FD001, 100 training engines run to failure.
- Target: RUL clipped at 125 cycles, the standard practice for this dataset.
- Features: 3 operational settings and 7 informative sensors, each with
  rolling mean and rolling std over an 8-cycle window (24 features total).
- Model: XGBoost regressor, selected against linear regression and random
  forest baselines on an engine-level 80/10/10 split (no engine's rows appear
  in more than one split, avoiding leakage).
- Validation performance: MAE about 16.0 cycles, RMSE about 21.1, R2 about 0.74.
- Risk levels: High below 30 predicted cycles, Medium below 70, Low otherwise.

### Regenerating the exported model

Everything in `models/` is produced by the notebook. Open it in VS Code (or
any Jupyter client) with the project environment as the kernel, or launch
Jupyter directly:

```bash
uv run --with jupyterlab jupyter lab session2_TrackB_with_Advanced_Module.ipynb
```

Run all cells. The export cell writes `model.pkl`, `scaler.pkl` and
`model_metadata.json` to `models/`, and evaluation figures to `outputs/`.
Training is seeded (`random_state = 42`), so results are reproducible.

## Advanced module: risk-based fleet prioritization

Given a fleet of engines and a limited number of maintenance slots, the
`/prioritize` endpoint ranks engines by a risk score derived from predicted
RUL, selects the top K for the available slots, and estimates the cost impact
of prioritizing versus doing nothing (scheduled maintenance cost versus
unscheduled failure cost, both configurable in the request). The Fleet
Prioritization page in the dashboard exposes this interactively. Cost figures
are illustrative assumptions, not verified airline data, and the estimate
inherits the model's prediction error; the API response says so explicitly.

## Team contributions

| Member | Contribution |
|---|---|
| Amil Hakim | Repository setup (uv, pinned requirements), FastAPI app and endpoints, explainability service, advanced module (fleet prioritization service and endpoint, cost impact estimate), README, end-to-end integration and testing |
| Irfan Johan | Model export artifacts, Streamlit dashboard: app entry point, the three pages, shared theme and components, API client |
| Faris | Pydantic request/response schemas, preprocessing service (server-side rolling-window feature engineering), prediction service (risk levels, recommendations) |
| Aiman Wafi | Notebook modeling pipeline (exploration, feature engineering, training, evaluation), model export and metadata design |
