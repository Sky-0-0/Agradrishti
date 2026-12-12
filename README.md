# Agradrishti

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white) ![PyTorch](https://img.shields.io/badge/PyTorch-TCNN-EE4C2C?logo=pytorch&logoColor=white) ![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)

**Agradrishti** (Sanskrit: _agra_ "ahead" + _dṛṣṭi_ "sight", "sight ahead of the event") is a predictive operations-intelligence pipeline for an Indian Railways-scale network. It simulates 312 weeks of the network (18 zones, 5,689 stations, 11,274 segments, 15,520 timetables, 67,453 weekly runs), trains a Temporal CNN on weekly per-timetable tensors, exports it to ONNX, and turns the 4-week forecast into ten classes of traceable operational decisions on a local dashboard.

> [!WARNING]
> **Data fidelity.** `Data/` is a simplified model of the real network. Rolling stock, freight, weather, demand shocks, events and all four forecast targets are simulated, so the scores measure recovery of simulated dynamics, not real-world accuracy.

## Features

- **Two commands end to end:** `Pipelines.ETL`, then `Pipelines.ML`. Each stage persists to SQLite; re-runs load instead of rebuild.
- **Memory first:** arrays downcast to the smallest safe dtype, lazy 12-week training windows, zstd blobs in one SQLite file. The full run ends at 2.19 GB commit.
- **Fast on a laptop CPU:** tensors in 18 s, TCNN in 9 min 21 s, all ten decision classes in 237 ms.
- **Runs on any backend:** ONNX Runtime picks TensorRT, CUDA, ROCm/MIGraphX, QNN NPU, DirectML, CoreML, OpenVINO or CPU at start-up.
- **Traceable decisions:** every decision has an ID and resolves to an engine, wagon, train or segment.
- **Reproducible by design:** one seed (`555`) drives the simulation (not yet tested, see SRS Appendix G).

## Current Status (December 12, 2026)

Last full run on CPU only (Ryzen 7 8840HS, 32 GB, `CPUExecutionProvider`). Metrics are in [0, 1], higher is better, on the held-out final 30% of the window (weeks 219-312), 4-week forecast from a 13-week lookback.

|Target|MASE|Concordance|Discrimination|Wasserstein|Sensitivity|
|---|---|---|---|---|---|
|**Overall**|0.36915|0.70042|0.80161|0.93470|0.78664|
|Attrition|0.56993|0.82963|0.90121|0.97268|0.86048|
|Detention|0.10378|0.63073|0.60248|0.96224|0.65475|
|Saturation|0.22625|0.54249|0.81581|0.81463|0.78438|
|Utilization|0.57665|0.79883|0.88694|0.98925|0.84694|

All five aggregate metrics are _Excellent_ under `Dashboard.Thresholds`. Detention is the weakest (MASE _Degraded_); Saturation is _Marginal_ on MASE, Concordance and Wasserstein. Early stopping fired at epoch 54 of 63.

|Metric|Definition|
|---|---|
|MASE|Skill versus persistence: `1 − MAE(model) / MAE(last value)`, clipped to [0, 1]|
|Concordance|Rank correlation of predicted vs actual change from the current week|
|Discrimination|Normalized average precision for the actual top-10% timetables|
|Wasserstein|`1 − mean quantile error / actual IQR` over the 10/25/50/75/90th percentiles|
|Sensitivity|Recall of the actual top-10% within the predicted top-10%|

### Scale and run profile

|Entity|Count|Entity|Count|
|---|---|---|---|
|Engines|12,235|Segments|11,274|
|Wagons|423,485|Stations|5,689|
|Weekly passenger runs|51,887|Timetables|15,520|
|Weekly freight runs|15,566|Event definitions|35 (20 realized)|
|Simulated weeks|312|Zones|18|

|Stage|Time / size|
|---|---|
|Fleet and instance build|0.6 s|
|Tensor build|18.0 s|
|Snapshot write|21.7 s (211.86 MB)|
|TCNN training|9 min 21 s|
|ONNX export and session|about 3 s|
|Adjudication (10 classes)|237 ms|
|Memory at end of run|2.19 GB commit|

### Decisions issued

|ID|Action|Count|
|---|---|---|
|A1|Withdrawal|Scheduled: 1,673 engines, 21,383 wagons · Immediate: 7 engines, 47,497 wagons|
|A2|Loco Link|560|
|A3|Relief Staging|388|
|N1|Speed Restriction|537|
|N2|Traffic Regulation|339|
|N3|Route Diversion|642|
|S1|Crossing Priority|11,168|
|S2|Rake Augmentation|12,503|
|S3|Recovery Allowance|195|
|S4|Crew Staging|326|
||**Total**|**97,218**|

## Requirements

|Item|Specification|
|---|---|
|OS|Windows (`Memory` calls `kernel32`; `Initialize.ps1` is PowerShell)|
|Language|Python 3.12+|
|Libraries|NumPy, SciPy, PyTorch, ONNX Runtime, orjson, zstandard, Rich, FastAPI, Uvicorn, Jinja2 (pinned in `pyproject.toml` and `uv.lock`)|
|Hardware tested|Ryzen 7 8840HS, 32 GB RAM, CPU only; GPUs and NPUs optional|
|Browser|Any modern browser; the dashboard loads fonts from Google Fonts|

## Architecture

```mermaid
flowchart LR
    J[("Data/*.json")] --> E["ETL: ravel · tokenize · encode · quantize"]
    E --> D[("SQLite: zstd blobs")]
    D --> S["SimulationEngine: fleet · weather · events · tensors"]
    S --> D
    S --> T["TCNN: PyTorch → ONNX"]
    T --> D
    T --> A["Adjudicator: A1-A3 N1-N3 S1-S4"]
    A --> W["Dashboard: FastAPI :8080"]
```

|Layer|Technology|
|---|---|
|Storage|SQLite (WAL), zstd-compressed NumPy blobs|
|Compute|NumPy, SciPy sparse, orjson|
|Model|PyTorch TCNN, exported to ONNX (opset 18)|
|Inference|ONNX Runtime: TensorRT, CUDA, ROCm/MIGraphX, QNN NPU, DirectML, CoreML, OpenVINO, CPU|
|Dashboard|FastAPI, Uvicorn, Jinja2, vanilla JS/CSS|
|Utilities|Rich async Logger and Loader, Timer, Memory, Transforms|

### Simulation and model

|Tensor|Shape|Content|
|---|---|---|
|**Features**|`(312, 15520, 34)`|4 target histories · 10 causal channels · 20 known-ahead leads|
|**Targets**|`(312, 15520, 4)`|Attrition · Detention · Saturation · Utilization|
|**Context**|`(15520, 12)`|Static per-timetable features|

Targets are clipped at mean + 3σ and standardized with training-window statistics only.

```
(Batch, 34 × 13) → (34, 13)
  → Conv1d(32, k=3, d=1) → SiLU → Conv1d(48, k=3, d=2) → SiLU → Conv1d(48, k=3, d=3) → SiLU → Dropout
  → FiLM (γ, β from the 12 context features)
  → concat[conv state · last-week features · 4-week target mean · last-week delta] → Linear
  → (Batch, 4 weeks × 4 targets) + learned sigmoid-gated persistence residual per target
```

- 13-week receptive field equals the lookback; head and FiLM are zero-initialized.
- AdamW, cosine annealing with ReduceLROnPlateau, Smooth L1 with learned per-target weights, gradient clipping, early stopping.
- Batch size, learning rate, weight decay, dropout, epochs and patience derive from data volume (last run: BS 4096, LR 1e-3, dropout 0.101, 63 epochs max, patience 7).
- Split: first 70% of weeks train (186 train, 32 validation), final 30% evaluate.

### Decision classes

Thresholds **S**, **A**, **D** are the training mean plus 1.0σ, 1.4σ and 2.1σ per target.

|Group|Classes|
|---|---|
|**Asset**|A1 Withdrawal · A2 Loco Link · A3 Relief Staging|
|**Network**|N1 Speed Restriction · N2 Traffic Regulation · N3 Route Diversion|
|**Schedule**|S1 Crossing Priority · S2 Rake Augmentation · S3 Recovery Allowance · S4 Crew Staging|

Triggers and outputs are in SRS Appendix D.

## Repository Layout

```
Agradrishti/
├── Initialize.ps1
├── pyproject.toml
├── uv.lock
├── Data/                     # Engines, Events, Rakes, Schedules, Segments, Stations, Trains, Wagons (JSON)
├── Pipelines/
│   ├── ETL.py                # ETL
│   └── ML.py                 # TCNN, SimulationEngine, AnalyticsEngine, Adjudicator, Dashboard, ML
├── Utilities/
│   ├── Configuration.py      # Every constant, schema, UI string
│   └── Utilities.py          # Logger, Timer, Memory, Loader, Database, Transforms, Summary
├── Documents/
│   ├── SRS.md
│   └── SDD.md
├── Logs/                     # Runtime logs (git-ignored)
└── .Database/Database        # SQLite store (git-ignored)
```

## Build and Run

```powershell
pwsh -ExecutionPolicy Bypass -File Initialize.ps1   # detects hardware, builds .venv
.\.venv\Scripts\Activate.ps1
py -m Pipelines.ETL   # builds statics from Data/*.json; re-run only when data changes
py -m Pipelines.ML    # simulate → train (first run) → adjudicate → serve
```

**After changing `Data/` or `Configuration`:** `Pipelines.ETL` rewrites only its own tables. Drop `SimulationSnapshot`, `Model` and `Decisions` to force the downstream stages to rebuild.

## Dashboard and API

Dark-mode single page, rendered once at start-up from embedded data, so it never queries the database at run time. Served on `http://127.0.0.1:8080`.

|Endpoint|Returns|
|---|---|
|`GET /`|Dashboard|
|`GET /Manifest`|Decision manifest (JSON)|
|`GET /Evaluations`|Model metrics (JSON)|

|Metric|Excellent ≥|Marginal ≥|
|---|---|---|
|Concordance|0.62|0.48|
|Sensitivity|0.68|0.52|
|Discrimination|0.72|0.58|
|MASE|0.28|0.18|
|Wasserstein|0.90|0.80|

The manifest is paginated (20 rows) and filterable by Asset, Network and Schedule; selecting a row opens its trace. Export saves the manifest and evaluations as timestamped JSON.

## Configuration

Everything lives in `Utilities/Configuration.py`: `Simulation`, `Analytics`, `Adjudicator`, `Dashboard`, `Schema` and `FS`. Modules declare no constants of their own.

## Documentation

- **Software Requirements Specification** (AGRADRISHTI-SRS-001): requirements, interfaces, decision classes, risk register, calculations, open items.
- **Software Design Document** (AGRADRISHTI-SDD-001): architecture, module design, storage and dashboard design, memory and error handling.

Where the documents and the code differ, the code is correct and the documents are updated to match.

## Status

Pipeline complete and run end to end on CPU. All figures above are from one run and are simulated-data scores. Same-seed reproducibility is untested. Known gaps are listed in SRS Appendix G.

## Author

Aryan.
