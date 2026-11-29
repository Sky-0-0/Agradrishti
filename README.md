# Agradrishti

> *Agradrishti* (Sanskrit: *agra* "ahead, foremost" + *dṛṣṭi* "sight") - sight ahead of the event.

**Predictive operations intelligence for a railway network.** Agradrishti simulates an Indian Railways-scale network (18 zones, 5,689 stations, 11,274 segments, 15,520 timetables, 67,453 weekly train runs), trains a Temporal CNN on weekly per-timetable tensors, and turns its 4-week forecasts into ten classes of traceable operational decisions on a live dashboard.

```
ETL  →  builds the static world      ML  →  simulates, learns, decides      Dashboard  →  shows the decisions
```

![Agradrishti Dashboard](Images/Dashboard.png)

> **Data fidelity notice.** The raw data in `Data/` is a simplified model of the real network and is **not 100% accurate**. Some attributes are approximated or missing and are filled from design defaults in the configuration. Entity counts reflect the dataset and the simulation scale, not a census of the real network. Rolling stock, freight trains, weather, demand shocks, events and all four forecast targets are simulated. See [Data & Fidelity](#data--fidelity).

---

## Results

Evaluated on the **held-out final 30% of the simulated window (weeks 219-312)**, which the model never saw in training or in normalization. The model forecasts 4 weeks ahead from a 13-week lookback. All metrics are in [0, 1], higher is better.

| Target          | MASE    | Concordance | Discrimination | Wasserstein | Sensitivity |
|-----------------|---------|-------------|----------------|-------------|-------------|
| **Overall**     | 0.36915 | 0.70042     | 0.80161        | 0.93470     | 0.78664     |
| Attrition       | 0.56993 | 0.82963     | 0.90121        | 0.97268     | 0.86048     |
| Detention       | 0.10378 | 0.63073     | 0.60248        | 0.96224     | 0.65475     |
| Saturation      | 0.22625 | 0.54249     | 0.81581        | 0.81463     | 0.78438     |
| Utilization     | 0.57665 | 0.79883     | 0.88694        | 0.98925     | 0.84694     |

| Metric         | Definition                                                                                                   |
|----------------|--------------------------------------------------------------------------------------------------------------|
| MASE           | Skill versus a persistence forecast: `1 − MAE(model) / MAE(last observed value)`, clipped to [0, 1]          |
| Concordance    | Rank correlation across timetables between predicted and actual change from the current week                 |
| Discrimination | Normalized average precision for ranking the actual top-10% timetables, relative to the 10% base rate        |
| Wasserstein    | Distribution match: `1 − mean quantile error / actual IQR` over the 10/25/50/75/90th percentiles             |
| Sensitivity    | Recall of the actual top-10% timetables within the predicted top-10%                                         |

**Reading the results**
- All five aggregate metrics are in the *Excellent* band of `Dashboard.Thresholds`.
- Attrition and Utilization are strong on every metric.
- Detention is the weakest target: MASE 0.104 is in the *Degraded* band, and Discrimination (0.602) and Sensitivity (0.655) are *Marginal*.
- Saturation is *Marginal* on MASE (0.226), Concordance (0.542) and Wasserstein (0.815).
- Training converged: early stopping fired at epoch 54 of 63, and validation loss was flat over the last ~10 epochs at a learning rate of 2e-5.

### Scale of the simulated world

| Entity                | Count   | | Entity               | Count          |
|-----------------------|---------|-|----------------------|----------------|
| Engines               | 12,235  | | Segments             | 11,274         |
| Wagons                | 423,485 | | Stations             | 5,689          |
| Weekly passenger runs | 51,887  | | Timetables           | 15,520         |
| Weekly freight runs   | 15,566  | | Event definitions    | 35 (20 realized)|
| Simulated weeks       | 312     | | Zones                | 18             |

### Run profile (CPU only: Ryzen 7 8840HS, 32 GB RAM, ONNX Runtime `CPUExecutionProvider`)

| Stage                             | Time / size       |
|-----------------------------------|-------------------|
| Fleet and instance build          | 0.6 s             |
| Tensor build                      | 18.0 s            |
| Snapshot write (database size)    | 21.7 s (211.86 MB)|
| TCNN training                     | 9 min 21 s        |
| ONNX export and session           | ~3 s              |
| Adjudication (all 10 classes)     | 237 ms            |
| Process memory at end of run      | 2.19 GB commit    |

### Decisions issued

| ID | Action                                 | Count (last run)                                                     |
|----|----------------------------------------|----------------------------------------------------------------------|
| A1 | Scheduled / Immediate Withdrawal       | Scheduled: 1,673 engines, 21,383 wagons · Immediate: 7 engines, 47,497 wagons |
| A2 | Loco Link                              | 560                                                                  |
| A3 | Relief Staging                         | 388                                                                  |
| N1 | Speed Restriction                      | 537                                                                  |
| N2 | Traffic Regulation                     | 339                                                                  |
| N3 | Route Diversion                        | 642                                                                  |
| S1 | Crossing Priority                      | 11,168                                                               |
| S2 | Rake Augmentation                      | 12,503 (12,503 attach · 0 detach)                                    |
| S3 | Recovery Allowance                     | 195                                                                  |
| S4 | Crew Staging                           | 326                                                                  |
|    | **Total**                              | **97,218**                                                           |

---

## Architecture

```mermaid
flowchart LR
    J[("Data/*.json")] --> E["ETL.py<br/>ravel · tokenize · encode · quantize"]
    E --> D[("SQLite<br/>zstd blobs")]
    D --> S["SimulationEngine<br/>fleet · weather · events · tensors"]
    S --> D
    S --> T["TCNN<br/>PyTorch → ONNX"]
    T --> D
    T --> A["Adjudicator<br/>A1-A3 N1-N3 S1-S4"]
    A --> W["Dashboard<br/>FastAPI :8080"]
```

Each stage persists to a single SQLite file (`.Database/Database`). Re-runs are incremental: an existing `SimulationSnapshot` or `Model` table is loaded instead of rebuilt.

| Layer          | Technology                                                                          |
|----------------|-------------------------------------------------------------------------------------|
| Storage        | SQLite (WAL), zstd-compressed NumPy blobs                                           |
| Compute        | NumPy, SciPy sparse, orjson                                                         |
| Model          | PyTorch TCNN, exported to ONNX (opset 18)                                           |
| Inference      | ONNX Runtime: TensorRT, CUDA, ROCm/MIGraphX, QNN NPU, DirectML, CoreML, OpenVINO, CPU |
| Dashboard      | FastAPI, Uvicorn, Jinja2, vanilla JS/CSS                                            |
| Utilities      | Rich-based async Logger and progress Loader, Timer, Memory, Transforms              |

---

## Quick Start

Windows is assumed: the PowerShell setup and the memory telemetry (`kernel32`) are Windows-specific.

```powershell
# One-time: detects hardware, builds .venv, installs matching packages
pwsh -ExecutionPolicy Bypass -File Initialize.ps1
.\.venv\Scripts\Activate.ps1
```

```bash
py -m Pipelines.ETL   # build statics from Data/*.json (re-run only when the data changes)
py -m Pipelines.ML    # simulate → train (first run) → adjudicate → serve
```

Open **http://127.0.0.1:8080**.

To force a rebuild after changing configuration, drop the `SimulationSnapshot` and/or `Model` tables:

```bash
py -c "import sqlite3; C = sqlite3.connect('.Database/Database'); C.executescript('DROP TABLE IF EXISTS SimulationSnapshot; DROP TABLE IF EXISTS Model;'); C.close()"
```

---

## Project Layout

| Path                         | Role                                                                           |
|------------------------------|--------------------------------------------------------------------------------|
| `Pipelines/ETL.py`           | `ETL`: JSON → ravel → encode → materialize → SQLite                            |
| `Pipelines/ML.py`            | `TCNN`, `SimulationEngine`, `AnalyticsEngine`, `Adjudicator`, `Dashboard`, `ML` |
| `Utilities/Configuration.py` | Every tunable: simulation, market, maintenance, model, schema, dashboard UI    |
| `Utilities/Utilities.py`     | `Logger`, `Timer`, `Memory`, `Loader`, `Database`, `Transforms`, `Summary`     |
| `Initialize.ps1`, `pyproject.toml`, `uv.lock` | Environment setup and pinned dependencies                     |
| `Data/`                      | `Engines` `Events` `Rakes` `Schedules` `Segments` `Stations` `Trains` `Wagons` (JSON) |
| `Images/`                    | README screenshots                                                             |
| `Logs/`, `.Database/Database`| Runtime logs and the SQLite store (git-ignored)                                |

---

## ETL

Turns eight JSON files into a compact, integer-encoded columnar store.

| Step              | What it does                                                                                           |
|-------------------|--------------------------------------------------------------------------------------------------------|
| Ravel             | Rows → columns per `Schema`. Lists → flat values + `\|Offsets`; dicts → COO sparse + `\|Keys`; nulls → typed defaults |
| Tokenize          | Composite keys (`A-B`) split into `Key\|0` / `Key\|1` once both halves are known station codes         |
| Encode            | Strings → `Forward` codes + sorted `Reverse` lookup; foreign keys remapped onto Station / Train encodings |
| Bitmask           | Event `Zones` and `Services` lists → one integer bitmask each (`*` = all)                              |
| Quantize          | Every array downcast to the smallest safe dtype (`uint8`…`uint64`, `int8`…`int32`, `float16` when in range) |
| Materialize       | Joins statics with configuration: loop lines, haulage, wagon design defaults for missing attributes, maintenance intervals, schedule day offsets, train priority and demand, speed limits, travel times, station adjacency graph |
| Write             | Drop and rewrite all tables in one transaction                                                          |

![ETL Console](Images/ETL.png)

---

## ML

### Simulation

Seeded, reproducible, 52 weeks per year over `SimulationWindow` (2021-2026, 312 weeks).

- **Fleet:** engine and wagon counts sized from demand, haulage and rake compositions; commissioning years from Beta distributions capped by class life; per-asset kilometrage, **PLC** (percent of life consumed), Poisson failures (**FOR**), haulage tariff, and state (`0` free · `1` assigned · `2` withdrawn). Wagon numbers carry a check digit.
- **Freight:** synthetic freight timetables (30% of passenger runs, `Freight.Share`) on random-walk routes over the station graph, weighted by market traffic.
- **Operations:** priority-scaled delays (0 is the highest priority) with cascades through schedule slack and rake links, engine/wagon assignment per run, rebalancing for engines above 80% utilization.
- **Maintenance:** six-rung engine ladder (IA, IB, IC, M12, IOH, POH) and four-rung wagon ladder (SchA, SchB, IOH, POH) driving hazard and availability.
- **Environment:** zone rain and temperature with seasonal cycles and AR(1) anomalies; AR(1) demand shocks per zone and service; two-harmonic seasonality; stochastic events with notice and recovery windows.

### Tensors

| Tensor       | Shape                 | Content                                                                                   |
|--------------|-----------------------|-------------------------------------------------------------------------------------------|
| **Features** | `(312, 15520, 34)`    | 4 target histories · 10 causal state channels · 20 known-ahead leads                      |
| **Targets**  | `(312, 15520, 4)`     | Attrition · Detention · Saturation · Utilization                                          |
| **Context**  | `(15520, 12)`         | Static per-timetable features: priority, frequency, service, distance, slack, signalling, lines, section health, delay, stop density, loop ratio, gradient |

- **Causal channels:** availability, volatility, queue and detention cascades, path rain and fog, temperature, demand shock, event load and event penalty.
- **Known-ahead leads (20):** seasonality (1 and 4 weeks), seasonal rain and fog, scheduled events (1-4 weeks), planned blocks (1-4 weeks), wagon hazard (1-4 weeks), engine hazard (1-4 weeks).
- **Targets:** Attrition (unplanned failure odds and wear risk), Detention (cascaded delay), Saturation (section queueing), Utilization (demand over capacity).

Targets are clipped at mean + 3σ. Features and targets are then standardized (per-timetable mean removed, global σ) using **training-window statistics only**.

### TCNN

```
(Batch, 34 × 13) → (34, 13)
  → Conv1d(32, k=3, d=1) → SiLU → Conv1d(48, k=3, d=2) → SiLU → Conv1d(48, k=3, d=3) → SiLU → Dropout
  → FiLM (γ, β from the 12 context features)
  → concat[conv state · last-week features · 4-week target mean · last-week delta] → Linear
  → (Batch, 4 weeks × 4 targets)  +  learned sigmoid-gated persistence residual per target
```

- The dilated stack has a 13-week receptive field, equal to the lookback.
- Heads and FiLM are zero-initialized; a learned sigmoid gate (initialized at 0.5) blends in the last observed value as a persistence term.
- Lazy 12-week chunked windows, so the full tensor is never unfolded in memory.
- AdamW with per-group learning rates, cosine annealing plus ReduceLROnPlateau, Smooth L1 with learned per-target loss weights, gradient clipping, early stopping.
- Batch size, learning rate, weight decay, dropout, epochs and patience are derived from the data volume, not fixed. Last run: BS 4096, LR 1e-3, dropout 0.101, weight decay 3e-4, max 63 epochs, patience 7.
- Split: first 70% of weeks for training (186 train / 32 validation), final 30% for evaluation.
- Trained weights are exported to **ONNX** and served through **ONNX Runtime** on the best backend found at start-up (see `Analytics.Backends`).
- Decisions use the forecast for the 4 weeks beyond the simulated window, computed from the last 13 weeks.

![TCNN Training](Images/Training.png)

### Adjudicator

Forecasts and infrastructure state become a **Decision Manifest**. Each decision has an ID, an affected entity, and a recommendation vector whose first element indexes `Adjudicator.Actions`. `ATT`, `DET`, `SAT`, `UTL` are the forecast Attrition, Detention, Saturation and Utilization of the affected train run. Thresholds **S**, **A** and **D** are the training mean of that target plus 1.0σ, 1.4σ and 2.1σ (so `ATT > D` means Attrition above mean + 2.1σ).

| ID | Class    | Trigger                                                                                      | Action (code)                                                       |
|----|----------|----------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| A1 | Asset    | Immediate: PLC ≥ 1.00, or PLC ≥ 0.95 with ≥ 3 failures and a failure rate > 2.5× the class mean. Scheduled: PLC ≥ 0.96, or PLC ≥ 0.85 with the same repeat-failure test, or lead engine of a train with `ATT > D` | Immediate (1) / Scheduled (0) Withdrawal + lowest-PLC same-class replacement, ordered by haulage exposure |
| A2 | Asset    | `ATT > A`, `UTL > S`, priority ≤ 4, hauled by an engine | Loco Link (2): swap in a same-class engine with PLC < 0.55 and no failures (lowest PLC first) |
| A3 | Asset    | `ATT > D` and (`SAT > A` or `DET > D`) | Relief Staging (8) at the origin station |
| N1 | Network  | Section load (annual tonnage ÷ capacity) > 0.85, or (`SAT > D` and `ATT > S`) | Speed Restriction (3): 30-75 km/h, scaled by the worst of load, `SAT` and `ATT` severity |
| N2 | Network  | `SAT > A`, `DET > A`, and priority ≥ 5 (lower-priority trains) | Traffic Regulation (4): hold at the origin station |
| N3 | Network  | Segment screening load > 0.95 (annual tonnage ÷ 350 per line), or mean forecast `SAT` along the segment > D | Route Diversion (5) via the neighbor with the lowest tonnage-to-capacity ratio |
| S1 | Schedule | Overlapping station occupancy where the higher-priority train has `DET > A` or `SAT > A` | Crossing Priority (6): the train with the larger score (priority × (1 + `DET`) ÷ (1 + `SAT`)) is held at a loop station (the last loop station if the station has none) |
| S2 | Schedule | `UTL > 0.92` (attach), or `UTL < 0.35` with more than 12 wagons (detach) | Rake Augmentation (7): ± wagons of the dominant class, capped by station EPL |
| S3 | Schedule | `DET > D` and not already in S1 | Recovery Allowance (9): 5-20 min, scaled by `DET` |
| S4 | Schedule | `DET > S` and projected duty (scheduled run + Detention-scaled time) ≥ 540 min | Crew Staging (10) at the last qualifying station (station category index ≥ 3) on the route |

Decision IDs: `A1-L0001` (locomotive) / `A1-W0001` (wagon), `N3-S0001` (segment), `A2-T0001` and the other classes (train).

---

## Dashboard

Dark-mode single page served by FastAPI. It is rendered once at start-up with the manifest, evaluations and decoded snapshot embedded, so it never queries the database at runtime.

| Endpoint       | Returns                  |
|----------------|--------------------------|
| `/`            | Dashboard                |
| `/Manifest`    | Decision manifest (JSON) |
| `/Evaluations` | Model metrics (JSON)     |

**Model Health:** five KPI cards with Excellent / Marginal / Degraded badges from `Dashboard.Thresholds`, plus one card per target (Target Confidence).

| Metric         | Excellent ≥ | Marginal ≥ |
|----------------|-------------|------------|
| Concordance    | 0.62        | 0.48       |
| Sensitivity    | 0.68        | 0.52       |
| Discrimination | 0.72        | 0.58       |
| MASE           | 0.28        | 0.18       |
| Wasserstein    | 0.90        | 0.80       |

![Model Health](Images/ModelHealth.png)

**Decision Manifest:** paginated table (20 rows per page), filterable by All / Asset / Network / Schedule, with IDs decoded to road numbers, wagon numbers, train numbers and station codes.

![Decision Manifest](Images/Manifest.png)

**Inspection & Trace:** selecting a row traces the entity back to the snapshot: engine class, traction, shed; wagon design, stock, depot; train type, service, priority; or station name, category, zone and division codes, platforms.

![Inspection & Trace](Images/Inspection.png)

**Export:** saves the manifest and evaluations as timestamped JSON.

---

## Configuration

Everything lives in `Utilities/Configuration.py`.

| Section       | Controls                                                                                          |
|---------------|---------------------------------------------------------------------------------------------------|
| `Simulation`  | Seed, window, maintenance ladders, noise, MTTR, freight, engines, segments, stations, wagons, services, priorities, market, maintenance, zone environment, seasonality |
| `Analytics`   | Backend priority, train/test split, targets, lookback, horizon, chunk sizes, database path        |
| `Adjudicator` | Action names                                                                                      |
| `Dashboard`   | Zones, divisions, health thresholds, HTML/CSS/JS                                                  |
| `Schema`      | Column types per JSON source                                                                      |
| `FS`          | Source path, primary key, foreign keys per table                                                  |

---

## Data & Fidelity

- **Raw data is approximate.** The files in `Data/` simplify the real network. Some attributes are approximated or missing; where wagon attributes (length, speed, tare weight, hotel load) are missing, they are filled from per-design defaults in `Configuration`.
- **Dataset sizes are a modeling choice.** Counts (5,689 stations, 11,274 segments, 15,520 timetables) reflect the data provided and the simulation scale, not the full real network.
- **Simulated entities.** Engines, wagons, freight trains, commissioning years, kilometrage, failures, weather, demand shocks and events are generated, not observed.
- **Targets are synthetic.** All four targets are formulas over the simulated state plus noise. The scores measure how well the model recovers the simulated dynamics, not real-world forecasting accuracy.
- **Noise is set by judgment, not fitted.** Weekly AR(1) persistence is 0.65 for rain, 0.70 for temperature and 0.95 for demand shocks. Persistent noise makes persistence-relative scores such as MASE depend on these settings.
