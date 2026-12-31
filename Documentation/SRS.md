# Software Requirements Specification

Agradrishti — Predictive Operations Intelligence for an Indian Railways-scale Network

---

|Field|Detail|
|---|---|
|Document ID|AGRADRISHTI-SRS-001|
|Version|2.0.0|
|Status|Rewritten to the Anusmarak template; synchronised to the code|
|Prepared By|Aryan|
|Date|December 12, 2026|

---

## Table of Contents

1. Introduction
    - 1.1 Purpose
    - 1.2 Scope
    - 1.3 Definitions and Acronyms
    - 1.4 References
    - 1.5 Document Overview
2. Overall Description
    - 2.1 Product Perspective
    - 2.2 Product Functions
    - 2.3 User Characteristics
    - 2.4 Operating Environment
    - 2.5 Design and Implementation Constraints
    - 2.6 Assumptions and Dependencies
3. Specific Requirements
    - 3.1 Functional Requirements
    - 3.2 External Interface Requirements
    - 3.3 Non-Functional Requirements

Appendix A: Software and Hardware Specifications · Appendix B: Data Schema · Appendix C: Memory Allocation · Appendix D: Decision Classes · Appendix E: Risk Assessment · Appendix F: Calculations · Appendix G: Open Items

---

## 1. Introduction

### 1.1 Purpose

This Software Requirements Specification defines the functional requirements, non-functional requirements, external interfaces and design constraints of Agradrishti. It is the reference for design and verification. The source is the final authority: where this document and the code differ, the code is correct and the document is updated to match.

The intended audience is the author and any reviewer of the project.

### 1.2 Scope

Product Name: Agradrishti (Sanskrit: _agra_ "ahead" + _dṛṣṭi_ "sight", "sight ahead of the event")

Agradrishti simulates an Indian Railways-scale network (18 zones, 5,689 stations, 11,274 segments, 15,520 timetables, 67,453 weekly train runs over 312 weeks), trains a Temporal CNN on weekly per-timetable tensors, and converts 4-week forecasts into ten classes of traceable operational decisions shown on a local web dashboard.

It is a batch decision-support pipeline, not a live control system. All rolling stock, freight trains, weather, demand shocks, events and the four forecast targets are simulated, so scores measure recovery of simulated dynamics, not real-world accuracy.

### 1.3 Definitions and Acronyms

|Term|Definition|
|---|---|
|ETL|Extract-transform-load stage that turns `Data/*.json` into integer-encoded columnar tables|
|TCNN|Temporal convolutional network, here with FiLM conditioning on static context|
|FiLM|Feature-wise linear modulation: a scale and shift predicted from the 12 context features|
|PLC|Percent of life consumed of an engine or wagon (age in weeks ÷ class life)|
|FOR|Failures per year (forced outage rate); in instances, the Poisson failure count to date|
|EPL|Station field used to cap rake length in S2 (coaches = EPL ÷ 24, clipped to 12-24)|
|Target|One of Attrition, Detention, Saturation, Utilization|
|Decision|One adjudicator output with ID, affected entity and recommendation vector|
|Snapshot|The simulated world (encodings, instances, tensors) persisted in SQLite|
|Forward / Reverse|Integer codes of an encoded string column, and its sorted lookup table|
|S, A, D|Per-target thresholds: training mean + 1.0, 1.4, 2.1 σ|
|ONNX|Open model format served through ONNX Runtime|
|MASE, Concordance, Discrimination, Wasserstein, Sensitivity|The five evaluation metrics (Appendix F.3)|
|FR / NFR / OI|Functional requirement / non-functional requirement / open item (Appendix G)|

### 1.4 References

|Document|Source|
|---|---|
|README.md|Agradrishti repository|
|PyTorch, ONNX Runtime documentation|pytorch.org, onnxruntime.ai|
|NumPy, SciPy documentation|numpy.org, scipy.org|
|FastAPI, Uvicorn, Jinja2 documentation|Respective projects|
|SQLite documentation (WAL, mmap)|sqlite.org|
|AGRADRISHTI-SDD-001 v2.0.0|Aryan, December 12, 2026|

### 1.5 Document Overview

Section 2 describes the product in context. Section 3 specifies the requirements in verifiable form, each with an identifier, priority and verification method. Appendices hold the software and hardware specification (A), data schema (B), memory allocation (C), decision classes (D), risk register (E), calculations (F) and open items (G). The Software Design Document (AGRADRISHTI-SDD-001) describes how each requirement is implemented.

---

## 2. Overall Description

### 2.1 Product Perspective

Agradrishti is a local, offline pipeline with no external compute. `ETL` builds the static world from eight JSON files, `ML` simulates, trains and adjudicates, and a FastAPI dashboard serves the result on `127.0.0.1:8080`. Both entry points share one SQLite file. The browser needs internet access only for Google Fonts.

```mermaid
%%{init: {"theme":"neutral","flowchart":{"curve":"linear"}}}%%
flowchart LR
  DATA[("Data/*.json<br/>8 sources")] --> ETL["<b>ETL</b><br/>ravel · encode · quantize"]
  ETL --> DB[("<b>SQLite</b><br/>zstd blobs")]
  DB --> ML["<b>ML</b><br/>simulate · train · adjudicate"]
  ML --> DB
  ML --> DASH(["<b>Dashboard</b><br/>127.0.0.1:8080"])
  DASH --> BR(["Browser"])
```

_System context: what the pipeline reads, stores and serves._

### 2.2 Product Functions

- Ingest and encode network data (stations, segments, trains, schedules, rakes, engines, wagons, events).
- Simulate fleets, freight timetables, weather, demand, events and maintenance over 312 weeks.
- Build 34-channel feature tensors, 4-channel target tensors and 12-feature static context.
- Train a TCNN, export it to ONNX and evaluate it on a held-out window with five metrics.
- Forecast 4 weeks beyond the window and issue ten classes of decisions.
- Present model health, target confidence, a filterable decision manifest, per-decision traces and JSON export.

### 2.3 User Characteristics

|User Class|Description|Technical Proficiency|
|---|---|---|
|Developer / Operator|The author: edits `Configuration`, reruns the pipelines, reads the logs|High|
|Analyst|Reads the dashboard, filters and exports the manifest|Low to medium|

### 2.4 Operating Environment

|Parameter|Specification|
|---|---|
|OS|Windows (memory telemetry via `kernel32`)|
|Runtime|Python 3.12+|
|Hardware tested|Ryzen 7 8840HS, 32 GB RAM, CPU only; GPUs and NPUs optional|
|Inference backends|TensorRT, CUDA, ROCm/MIGraphX, QNN NPU, DirectML, CoreML, OpenVINO, CPU|
|Storage|SQLite file `.Database/Database`, 211.86 MB after a full run|
|Browser|Any modern browser; fonts load from Google Fonts|

### 2.5 Design and Implementation Constraints

|Constraint|Specification|
|---|---|
|Language|Python 3.12+ (`type` aliases, `match`, walrus-heavy style)|
|Design priorities|Memory allocation first, then execution speed, then source compactness|
|Constants|Every tunable lives in `Utilities/Configuration.py`; no module declares its own; there is no runtime configuration file|
|Naming|PascalCase for classes, methods, locals and constants; private members `_PascalCase`|
|Memory|Arrays downcast to the smallest safe dtype; tensors built once and freed with `del`; training windows unfolded lazily in 12-week chunks|
|Reproducibility|One seed (555): a seeded NumPy generator and `torch.manual_seed`|
|Normalization|Targets and features normalized with training-window statistics only|
|Persistence|One SQLite file (WAL, `synchronous=OFF`) of zstd-compressed NumPy blobs|
|Compute|All local; no external API calls|
|Pipeline architecture|Two entry points (`Pipelines.ETL`, `Pipelines.ML`). Each ML stage loads its stored table if present, otherwise builds and writes it|

### Current Status (December 12, 2026)

The pipeline has run end to end on CPU. Results in this document are from that single run. Same-seed reproducibility (NFR-05) has not been tested, and Detention and Saturation scores are below the _Excellent_ band on several metrics (OI-6).

**Validation gate:** no result here is to be read as real-world forecasting skill. `Data/` is an approximation and every target is simulated (OI-5).

### 2.6 Assumptions and Dependencies

Assumptions:

1. The files in `Data/` match `Configuration.Schema`. They approximate the real network; missing wagon attributes are filled from per-design defaults.
2. Weekly AR(1) persistence (0.65 rain, 0.70 temperature, 0.95 demand) and noise levels are set by judgment, not fitted.
3. Dataset sizes are a modelling choice, not a census of the network.

Dependencies:

1. NumPy, SciPy, PyTorch, ONNX Runtime, orjson, zstandard, Rich, FastAPI, Uvicorn and Jinja2, pinned in `pyproject.toml` and `uv.lock`.
2. `Initialize.ps1` to detect hardware and install matching packages into `.venv`.
3. For non-CPU inference, the matching ONNX Runtime provider, `torch_directml` or `openvino`.

---

## 3. Specific Requirements

### 3.1 Functional Requirements

Priority levels: High — required for a working pipeline; Medium — required for the complete demo.

```mermaid
%%{init: {"theme":"neutral","flowchart":{"curve":"linear"}}}%%
flowchart LR
  subgraph ETLB["ETL"]
    direction LR
    R["Ravel"] --> T["Tokenize"] --> E["Encode"] --> Q["Quantize"] --> M["Materialize"]
  end
  subgraph MLB["ML"]
    direction LR
    S["Simulate<br/>instances · tensors"] --> TR["Train TCNN<br/>export ONNX"] --> EV["Evaluate<br/>forecast"] --> AD["Adjudicate<br/>10 classes"] --> DS["Dashboard"]
  end
  M --> DB[("SQLite")] --> S
```

_Pipeline stages. Each ML stage persists its table and is skipped when the table exists._

---

#### 3.1.1 Ingestion (ETL)

|ID|Requirement|Priority|Verification|
|---|---|---|---|
|FR-01|The ETL shall read the eight JSON sources listed in `FS` and ravel rows to columns per `Schema`: lists to flat values plus an `Offsets` column, dicts to sparse COO plus a `Keys` column, nulls to typed defaults (NaN, 0, False, empty string).|High|ETL log shows the ingestion step; no exception|
|FR-02|The ETL shall split composite keys (`A-B`) into two key columns (index 0 and 1) when both halves are known primary-key values, encode strings to `Forward`/`Reverse` codes, remap foreign keys, and encode event zones and services as bitmasks (`*` = all).|High|Encodings present for every string column; event bitmasks are integers|
|FR-03|Every array shall be downcast to the smallest safe dtype before storage; object arrays shall be rejected with `TypeError`.|High|Stored dtypes inspected in the table; object array raises|
|FR-04|The ETL shall materialize statics (loop lines, haulage, wagon design defaults, maintenance intervals, schedule day offsets, train priority and demand, speed limits, travel times, segment path index, adjacency graph) and drop and rewrite every table it owns.|High|Tables present after a run (Appendix B)|

---

#### 3.1.2 Simulation

|ID|Requirement|Priority|Verification|
|---|---|---|---|
|FR-05|The simulation shall be seeded and cover `SimulationWindow` (2021-2026) at 52 weeks per year, giving 312 weeks.|High|Tensor first dimension is 312|
|FR-06|The simulation shall size engine and wagon fleets from demand, haulage and rake compositions, assign commissioning years (Beta-distributed, capped by class life), kilometrage, PLC, Poisson failures and state (0 free, 1 assigned, 2 withdrawn), and give wagons a 10-digit number with a check digit.|High|Instances log line; fleet counts 12,235 engines, 423,485 wagons|
|FR-07|The simulation shall add synthetic freight timetables (`Freight.Share` = 30% of passenger weekly runs) on random-walk routes over the station graph, with priority-scaled delays, schedule-slack and rake-link cascades, engine rebalancing above 80% utilization and same-engine turnaround links.|Medium|Weekly freight runs 15,566 of 67,453|
|FR-08|The simulation shall generate zone rain and temperature (seasonal plus AR(1) anomalies), AR(1) demand shocks, two-harmonic seasonality and stochastic events with notice and recovery windows.|High|Weather and demand tensors present in the snapshot build|
|FR-09|The simulation shall derive maintenance hazard and availability from the six-rung engine ladder (IA, IB, IC, M12, IOH, POH) and the four-rung wagon ladder (SchA, SchB, IOH, POH).|High|Hazard and availability channels non-constant|

---

#### 3.1.3 Tensors

|ID|Requirement|Priority|Verification|
|---|---|---|---|
|FR-10|The system shall build Features `(312, 15520, 34)`, Targets `(312, 15520, 4)` and Context `(15520, 12)`. Targets are clipped at mean + 3σ; features and targets are standardized with training-window statistics only.|High|Tensor shapes in the log; first 218 weeks have mean about 0|

---

#### 3.1.4 Model

|ID|Requirement|Priority|Verification|
|---|---|---|---|
|FR-11|The TCNN shall map a 13-week lookback of 34 channels, conditioned by FiLM on the 12 context features, to a 4-week forecast of 4 targets, with a learned sigmoid-gated persistence term per target.|High|Model output shape `(Batch, 16)`|
|FR-12|Training shall derive batch size, learning rate, weight decay, dropout, epochs and patience from data volume; use AdamW with per-group learning rates, cosine annealing with plateau reduction, Smooth L1 with learned per-target weights, gradient clipping and early stopping; the best validation state shall be restored.|High|Architecture log line; best state loaded after the last epoch|
|FR-13|The trained model shall be exported to ONNX (opset 18) and served through ONNX Runtime on the best available backend.|High|ONNX bytes stored in the `Model` table; session established|
|FR-14|The evaluation shall report MASE, Concordance, Discrimination, Wasserstein and Sensitivity, overall and per target, on the final 30% of weeks.|High|Evaluations stored and logged (Section 3.3.1 results)|

---

#### 3.1.5 Adjudication

|ID|Requirement|Priority|Verification|
|---|---|---|---|
|FR-15|The adjudicator shall issue decision classes A1-A3, N1-N3 and S1-S4 (Appendix D) from the forecast and infrastructure state, using thresholds S, A, D = training mean + 1.0, 1.4, 2.1 sigma per target.|High|Per-class counts logged; total 97,218|
|FR-16|Each decision shall carry an ID, entity, action, target, zone, division and details, resolved to road numbers, wagon numbers, train numbers, segments and station codes.|High|Manifest fields populated for every row|

---

#### 3.1.6 Dashboard

|ID|Requirement|Priority|Verification|
|---|---|---|---|
|FR-17|The dashboard shall serve `/`, `/Manifest` and `/Evaluations`; show five health KPIs with Excellent/Marginal/Degraded badges, per-target confidence, a manifest paginated at 20 rows and filterable by Asset/Network/Schedule, a detail panel per decision, and JSON export.|High|Open `http://127.0.0.1:8080`; filter, page, select and export|

---

#### 3.1.7 Persistence, Backends and Logging

|ID|Requirement|Priority|Verification|
|---|---|---|---|
|FR-18|Each stage shall persist to SQLite and later runs shall load the stored table instead of rebuilding; dropping a table shall force that stage to rebuild.|Medium|Second run skips simulation, training and adjudication|
|FR-19|The logger shall write timestamped lines to the console and to `Logs/<Target>.log`, truncated at each run, without blocking callers.|Medium|`Logs/ETL.log` and `Logs/ML.log` present after a run|
|FR-20|The system shall walk `Analytics.Backends` in priority order and use the first available framework and device, falling through to CPU when none is available.|Medium|Backend log line names framework, device and provider|

---

### 3.2 External Interface Requirements

#### 3.2.1 User Interfaces

|ID|Interface|Specification|
|---|---|---|
|UI-01|Web Dashboard|Dark-mode single page on `127.0.0.1:8080`: KPI cards, target cards, manifest table, detail panel, export|
|UI-02|Console|Rich console output of the same lines written to the logs; output only|
|UI-03|Progress|Rich progress bar with live loss and epoch fields during training and evaluation|
|UI-04|Export|Browser download (File System Access API with download fallback) of manifest and evaluations as timestamped JSON|

#### 3.2.2 Platform Interfaces

|Interface|Specification|Notes|
|---|---|---|
|Input data|Eight JSON files under `Data/`, typed by `Configuration.Schema`|Engines, Events, Rakes, Schedules, Segments, Stations, Trains, Wagons|
|Store|SQLite file `.Database/Database`|Tables listed in Appendix B|
|Memory telemetry|`kernel32` `K32GetProcessMemoryInfo` through `ctypes`|Windows only (OI-2)|
|Inference|ONNX Runtime providers: TensorRT, CUDA, ROCm/MIGraphX, QNN, CoreML, OpenVINO, CPU; DirectML through `torch_directml`|Provider options per backend|
|Logs|`Logs/*.log`|Mode `w`, one file per target|

#### 3.2.3 Communication Interfaces

|Protocol|Configuration|Purpose|
|---|---|---|
|HTTP|Uvicorn on `127.0.0.1:8080`, log level error|`GET /` (HTML), `GET /Manifest` and `GET /Evaluations` (JSON)|
|CLI|`py -m Pipelines.ETL`, `py -m Pipelines.ML`|Run the two stages|

---

### 3.3 Non-Functional Requirements

Values are measured on the last CPU run unless marked as a target.

#### 3.3.1 Performance

|ID|Requirement|Target / Measured|Verification Method|
|---|---|---|---|
|NFR-01|Tensor build time|18.0 s measured|`Simulation` log line|
|NFR-02|TCNN training time (CPU)|9 min 21 s measured|Per-epoch `TCNN` log lines|
|NFR-03|Adjudication of all classes|237 ms measured|`Adjudicator` log line|
|NFR-04|Snapshot write time|21.7 s measured|`ML` log line|

**Last-run results (held-out weeks 219-312).**

|Target|MASE|Concordance|Discrimination|Wasserstein|Sensitivity|
|---|---|---|---|---|---|
|Overall|0.36915|0.70042|0.80161|0.93470|0.78664|
|Attrition|0.56993|0.82963|0.90121|0.97268|0.86048|
|Detention|0.10378|0.63073|0.60248|0.96224|0.65475|
|Saturation|0.22625|0.54249|0.81581|0.81463|0.78438|
|Utilization|0.57665|0.79883|0.88694|0.98925|0.84694|

#### 3.3.2 Reliability

|ID|Requirement|Verification Method|
|---|---|---|
|NFR-05|Reproducibility: the same seed shall give the same snapshot. Status: by design, not yet tested (OI-4).|Build twice; compare tensors|
|NFR-06|Training shall stop early when validation loss stops improving (fired at epoch 54 of 63).|Training log|
|NFR-07|Held-out aggregate metrics shall be in the Excellent band of `Dashboard.Thresholds` (all five met in the last run).|Dashboard KPI badges|
|NFR-08|Logging shall never block a calling thread (queue-based, by design).|Code inspection|
|NFR-09|A missing optional backend shall fall back without failing start-up; the CPU provider is the last entry.|Start with no GPU provider installed|
|NFR-10|A missing table shall make its stage rebuild; any other read or write failure shall raise `RuntimeError` naming the table.|Drop a table; corrupt a blob|

#### 3.3.3 Security

|ID|Requirement|
|---|---|
|NFR-11|The dashboard shall bind to loopback only (default host `127.0.0.1`).|
|NFR-12|The dashboard shall expose read-only endpoints and shall not query the database at run time (page rendered once with embedded data).|
|NFR-13|The pipeline shall make no external API calls and hold no credentials; only the browser fetches Google Fonts.|

#### 3.3.4 Portability

|ID|Requirement|Verification Method|
|---|---|---|
|NFR-14|The pipeline shall run on Windows; other platforms are unsupported because `Memory` uses `kernel32` (OI-2).|Start on Windows|
|NFR-15|The code shall run on Python 3.12+.|Interpreter version check|
|NFR-16|Inference shall go through ONNX Runtime so one trained model serves every backend.|Same stored ONNX bytes on two backends|

#### 3.3.5 Environmental

|ID|Requirement|Target / Measured|Verification Method|
|---|---|---|---|
|NFR-17|Process memory at end of run|2.19 GB commit measured|`Memory.Total()` in the log|
|NFR-18|Database size after a full run|211.86 MB measured|`Database.Size` in the log|
|NFR-19|Training shall run on a laptop CPU with 32 GB RAM without a GPU|Met on Ryzen 7 8840HS|Last run|

---

## Appendix A: Software and Hardware Specifications

|Component|Role|Notes|
|---|---|---|
|Python 3.12+|Runtime|`type` aliases, `match`, walrus|
|NumPy, SciPy|Simulation, sparse algebra, adjudication|Vectorized; seeded `default_rng`|
|PyTorch|TCNN definition and training|CPU threads = half the cores|
|ONNX Runtime|Inference and evaluation|Opset 18 export|
|orjson, zstandard|JSON ingestion and serialization, blob compression|—|
|SQLite|Persistence|WAL, 128 MB cache, 1 GB mmap|
|Rich|Logger console and progress bar|—|
|FastAPI, Uvicorn, Jinja2|Dashboard|Vanilla JS/CSS|
|Ryzen 7 8840HS, 32 GB|Test machine|`CPUExecutionProvider`|

---

## Appendix B: Data Schema

### Sources

|Source|Primary key|Key fields|
|---|---|---|
|Engines|Class|Service, Traction, Power, MPS, TareWeight, Axles, RegenEfficiency, CL, ladder (IA, IB, IC, M12, IOH, POH, IOHMD, POHMD), REKM, FOR|
|Events|Name|Category, NoticeWeeks, RecoveryWeeks, Window, Zones, Services, Severity, CautionSpeed, BlockDuration, AnnualFrequency|
|Rakes|RakeNo|Trains, Design, CDOs, Composition|
|Schedules|TrainNo|Stops (Station, Arrival, Departure, Platform)|
|Segments|Key (`A-B`)|Group, Distance, Line, Signalling, RulingGradient|
|Stations|Code|Name, Category, Zone, Division, Location, Platforms, EPL|
|Trains|TrainNo|Name, Type, Frequency|
|Wagons|Class|Stock, Design, Accommodation, AC, Capacity, Length, MPS, TareWeight, HotelLoad, CL, REKM|

### Stored tables

Every table has the columns `KEY TEXT PRIMARY KEY, DTYPE, SHAPE, BYTES, BLOB`.

|Table|Written by|Contents|
|---|---|---|
|`Engines`, `Events`, `Rakes`, `Schedules`, `Segments`, `Stations`, `Trains`, `Wagons`|ETL|Materialized statics|
|`Encodings`, `Graph`|ETL|`Forward`/`Reverse` codes; symmetric sparse adjacency|
|`SimulationSnapshot`|ML|Encodings, Instances, Tensors (Features, Targets, CTX, Normalizations)|
|`Model`|ML|Weights (TCNN state, ONNX bytes), Evaluations, Predictions|
|`Decisions`|ML|Manifest per decision class|

---

## Appendix C: Memory Allocation

### Process

|Item|Size|Notes|
|---|---|---|
|Process commit at end of run|2.19 GB|Measured|
|Snapshot on disk|211.86 MB|Measured; zstd|
|Features tensor|about 329 MB|Computed: 312 × 15,520 × 34 × 2 B (float16)|
|Targets tensor|about 39 MB|Computed: 312 × 15,520 × 4 × 2 B|
|Context tensor|about 0.4 MB|Computed: 15,520 × 12 × 2 B|
|Training input buffer|about 7 MB|Computed: batch 4096 × 442 × 4 B, preallocated once|

### Rules

|Rule|Detail|
|---|---|
|Quantization|Integers to the smallest fitting type; floats to float16 when the maximum magnitude is below 65504, else float32|
|Windows|Training and evaluation windows are unfolded per 12-week chunk, never for the whole tensor|
|Lifetime|Intermediate arrays are deleted with `del` as soon as consumed|
|Trade-off|float16 keeps about three significant digits; accepted under the memory-first priority|

---

## Appendix D: Decision Classes

ATT, DET, SAT, UTL are the forecast Attrition, Detention, Saturation and Utilization of the affected train run; S, A, D are the training mean plus 1.0, 1.4 and 2.1 sigma. Priority 0 is the highest priority, 7 the lowest.

|ID|Action|Trigger|Output|
|---|---|---|---|
|A1|Scheduled / Immediate Withdrawal|Immediate: PLC ≥ 1.00, or PLC ≥ 0.95 with ≥ 3 failures and failure rate > 2.5× class mean. Scheduled: PLC ≥ 0.96, or PLC ≥ 0.85 with the repeat-failure test, or lead engine of a run with ATT > D|Lowest-PLC same-class replacement not itself withdrawn; ordered by haulage exposure|
|A2|Loco Link|ATT > A, UTL > S, priority ≤ 4, hauled by an engine|Same-class engine with PLC < 0.55 and no failures; one per train|
|A3|Relief Staging|ATT > D and (SAT > A or DET > D)|Origin station|
|N1|Speed Restriction|Section load > 0.85, or (SAT > D and ATT > S)|30-75 km/h|
|N2|Traffic Regulation|SAT > A, DET > A, priority ≥ 5|Hold at origin station|
|N3|Route Diversion|Segment screening > 0.95, or mean SAT along the segment > D|Neighbour with the lowest tonnage-to-capacity ratio|
|S1|Crossing Priority|Overlapping station occupancy where the higher-priority train has DET > A or SAT > A|Lower-priority train (higher priority score) held at a loop station|
|S2|Rake Augmentation|UTL > 0.92 (attach) or UTL < 0.35 with more than the minimum wagons (detach)|± wagons of the dominant class, capped by EPL|
|S3|Recovery Allowance|DET > D and not in S1|5-20 minutes|
|S4|Crew Staging|DET > S and projected duty ≥ 540 min|Last station with category code ≥ 3 before the end of the run|

Decision IDs: `A1-L0001` (locomotive), `A1-W0001` (wagon), `N3-S0001` (segment), and `<class>-T0001` for train-level classes.

Issued in the last run:

|A1|A2|A3|N1|N2|N3|S1|S2|S3|S4|Total|
|---|---|---|---|---|---|---|---|---|---|---|
|70,560|560|388|537|339|642|11,168|12,503|195|326|97,218|

---

## Appendix E: Risk Assessment

### Risk Register

|ID|Risk|Probability|Impact|
|---|---|---|---|
|R-01|Simulated-data scores are read as real-world accuracy|Medium|High|
|R-02|Memory exhaustion on a machine smaller than the test machine|Medium|Medium|
|R-03|Detention and Saturation forecasts stay below the Excellent band|High|Medium|
|R-04|Stale downstream tables after an ETL re-run (`SimulationSnapshot`, `Model`, `Decisions` are not invalidated)|Medium|High|
|R-05|ETL interrupted between the drop and the last table write leaves a partial store|Low|Medium|
|R-06|Requested backend or provider missing at start-up|Medium|Low|
|R-07|Same seed does not give the same snapshot across library versions or platforms|Medium|Medium|
|R-08|float16 quantization loses precision in stored tensors|Low|Medium|
|R-09|A consecutive schedule stop pair with no matching segment maps silently to the wrong segment|Low|Medium|
|R-10|Dashboard fonts unavailable offline|Medium|Low|
|R-11|Windows-only `Memory` stops the pipeline elsewhere|Medium|Medium|

### Mitigation and Contingency

|Risk|Mitigation|Trigger|Contingency|
|---|---|---|---|
|R-01|Data-fidelity warning in README and Section 1.2; stated in every results table|Results quoted outside this repository|Quote with the simulation caveat|
|R-02|Quantization, lazy 12-week windows, preallocated buffers, `del` after use|Out-of-memory error|Lower `Chunk` in `Configuration`|
|R-03|Learned per-target loss weights; persistence residual|MASE in the Degraded band|Revisit Detention channels and noise settings|
|R-04|Documented rebuild rule in README|Data or configuration changed|Drop the three tables, rerun `Pipelines.ML`|
|R-05|Re-run ETL to completion|Missing table on the next run|Rerun `Pipelines.ETL`|
|R-06|Priority walk with CPU provider last; failures caught and skipped|Backend log line shows CPU unexpectedly|Install the provider package|
|R-07|Single seed; NFR-05 test planned|Tensors differ between two builds|Pin library versions in `uv.lock`|
|R-08|Smallest-safe-dtype only when the range fits|Metric drift after a quantization change|Store the affected tensor as float32|
|R-09|Segments file covers the schedule graph|Path index points at an unrelated segment|Add an existence check in `_Materialize`|
|R-10|Page degrades to system fonts|Fonts blocked|Self-host fonts|
|R-11|Documented in README and OI-2|Start-up `AttributeError` on `ctypes.windll`|Guard `Memory` for non-Windows|

---

## Appendix F: Calculations

### F.1 Target and Feature Construction

|Quantity|Definition|
|---|---|
|Attrition|0.5 × (unplanned failure odds + wear risk)|
|Detention|Cascaded detention minutes per timetable-week|
|Saturation|Section and platform queueing (QD)|
|Utilization|Demand ÷ maximum demand|
|Clipping and scaling|Each target clipped at mean + 3σ, then standardized with training-window mean and σ|
|Features (34)|4 target histories · 10 causal channels · 20 known-ahead leads (seasonal, event, block, wagon-hazard and engine-hazard leads of 1-4 weeks)|

### F.2 Thresholds

For each target, S = mean + 1.0σ, A = mean + 1.4σ, D = mean + 2.1σ, using the training-window normalization statistics.

### F.3 Evaluation Metrics

Weekly windows, per target; forecasts and actuals are averaged over the 4-week horizon.

|Metric|Definition|
|---|---|
|MASE|`1 − MAE(model) / MAE(last value)`, clipped to [0, 1]|
|Concordance|Rank correlation across timetables of predicted vs actual change from the current week, averaged over weeks|
|Discrimination|`(average precision − 0.10) / 0.90` for the actual top-10% timetables|
|Wasserstein|`1 − mean(abs quantile error) / actual IQR` at the 10/25/50/75/90th percentiles|
|Sensitivity|Recall of the actual top-10% within the predicted top-10%|

Bands (`Dashboard.Thresholds`, Excellent ≥ / Marginal ≥): Concordance 0.62/0.48, Sensitivity 0.68/0.52, Discrimination 0.72/0.58, MASE 0.28/0.18, Wasserstein 0.90/0.80.

### F.4 Training Hyperparameter Derivation

`NP` = parameter count (17,624). `WEP` = `((TrainWeeks − 13 − 4 + 1) ÷ Stride) × Timetables`. Validation weeks = 32 of 218.

|Quantity|Rule|Last run|
|---|---|---|
|Batch size|`2^clamp(floor(log2(1.4142 × WEP / 350)), 8, 14)`|4096|
|Learning rate|`5e-4 × sqrt(BS / 1024)`; head ×1.5; scalar parameters ×2.5|1e-3|
|Dropout|`0.08 + 0.08 × min(1, 20 × NP / WEP)`|0.101|
|Weight decay|`clamp(0.35 / sqrt(WEP), 2e-4, 1e-3)`|—|
|Max epochs|`round(clamp(4800 × NP / WEP, 28, 63) / Patience) × Patience`|63|
|Patience|`max(5, round(0.11 × clamp(4800 × NP / WEP, 28, 63)))`|7|

---

## Appendix G: Open Items

|ID|Item|Status|
|---|---|---|
|OI-1|Dashboard CSS uses `z-IDX` (twice) and `inset-x`, which are not valid CSS properties; the scanline overlay, sticky header stacking and card accent bar may not render as intended|Open; use `z-index` and `inset-inline`|
|OI-2|`Memory` is Windows-only (`ctypes.windll`); the pipeline fails to start elsewhere|Accepted; documented in README|
|OI-3|Configuration key `Priorities` is misspelled; it is used consistently so behaviour is correct|Accepted|
|OI-4|NFR-05 (same seed, same snapshot) has not been tested|Open|
|OI-5|All targets are synthetic; metrics do not measure real-world forecasting skill|Accepted; stated in README|
|OI-6|Detention MASE (0.104) is Degraded; Detention Discrimination and Sensitivity and Saturation MASE, Concordance and Wasserstein are Marginal|Open|
|OI-7|`Pipelines.ETL` drops and rewrites only its own tables; `SimulationSnapshot`, `Model` and `Decisions` are not invalidated, so they go stale after a data or configuration change|Open; drop them manually (README)|
|OI-8|ETL writes are not atomic: `DROP` runs first and each table is committed on its own|Open|
|OI-9|S2 freight limits (58 maximum, 30 minimum wagons) test priority ≥ 8, but the highest configured priority is 7, so that branch never applies|Open|
|OI-10|Engine index 0 is also the "no engine" value in `Trains.Engines`, so engine 0 is never counted as hauling a run|Open|
|OI-11|`_Materialize` does not check that every consecutive schedule stop pair exists in `Segments`|Open|

---

Document Status: Approved Maintained By: Aryan
