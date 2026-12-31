# Software Design Document

**Agradrishti — Predictive Operations Intelligence for an Indian Railways-scale Network**

---

|Field|Detail|
|---|---|
|**Document ID**|AGRADRISHTI-SDD-001|
|**Version**|2.0.0|
|**Status**|Rewritten to the Anusmarak template; synchronised to the code|
|**Prepared By**|Aryan|
|**Date**|December 12, 2026|

---

## Table of Contents

1. Introduction
2. Design Constraints and Coding Standards
3. Architectural Overview
4. Module Design
    - 4.1 Utilities (Configuration, Logger, Timer, Memory, Loader, Database, Transforms, Summary)
    - 4.2 ETL
    - 4.3 SimulationEngine
    - 4.4 TCNN
    - 4.5 AnalyticsEngine
    - 4.6 Adjudicator
    - 4.7 Dashboard
    - 4.8 ML (Orchestrator)
5. Data Design
6. Interface Design
7. Memory Design
8. Error Handling Strategy
9. Build Configuration

Appendix A: Class Index · Appendix B: File Tree

---

## 1. Introduction

### 1.1 Purpose

This Software Design Document describes the architecture, modules, data and interfaces of **Agradrishti** as built. It is the design companion of AGRADRISHTI-SRS-001. The source is the final authority: where this document and the code differ, the code is correct and the document is updated to match. Class bodies are not repeated here; they live in `Pipelines/` and `Utilities/`.

### 1.2 Scope

All Python code: `Pipelines/ETL.py`, `Pipelines/ML.py`, `Utilities/Utilities.py` and `Utilities/Configuration.py`. The JSON data files and the PowerShell environment setup are out of scope.

### Run Note (December 12, 2026)

The pipeline has run end to end on CPU (Ryzen 7 8840HS, 32 GB). All figures in this document are from that run. Same-seed reproducibility is untested (SRS OI-4), and all targets are simulated.

### 1.3 Definitions and Acronyms

Definitions from AGRADRISHTI-SRS-001 §1.3 apply. Additional terms:

|Term|Definition|
|---|---|
|**SDD**|Software Design Document|
|**WAL**|SQLite write-ahead logging|
|**COO / CSR / CSC**|Sparse formats: coordinate, compressed sparse row, compressed sparse column|
|**Ravel**|Turning row records into typed columns|
|**Quantize**|Downcasting an array to the smallest safe dtype (`Transforms.Quantize`)|
|**Chunk**|12 weeks of lazily unfolded training windows|
|**Manifest**|The dictionary of decisions per class written to `Decisions`|
|**Run**|One weekly occurrence of a timetable (67,453 in total)|

### 1.4 References

|Document|Source|
|---|---|
|AGRADRISHTI-SRS-001 v2.0.0|Aryan, December 12, 2026|
|PyTorch, ONNX Runtime documentation|pytorch.org, onnxruntime.ai|
|NumPy, SciPy documentation|numpy.org, scipy.org|
|SQLite documentation|sqlite.org|
|FastAPI, Jinja2 documentation|Respective projects|

### 1.5 Document Overview

Section 2 states the constraints and coding standards. Section 3 describes the architecture and stage map. Sections 4-8 specify modules, data, interfaces, memory and error handling. Section 9 lists the build configuration. Appendices give a class index and the file tree.

---

## 2. Design Constraints and Coding Standards

### 2.1 Design Constraints

|Constraint|Specification|
|---|---|
|**Language**|Python 3.12+ (`type` aliases, `match`, walrus-heavy style)|
|**Design priorities**|Memory allocation first, then execution speed, then source compactness. A choice that trades one against another is recorded in the affected module's notes|
|**Constants**|Every tunable lives in `Configuration`; no module declares its own. There is no runtime configuration file: changing a value means editing it and rerunning|
|**Memory**|Arrays downcast with `Transforms.Quantize`; tensors built once and freed with `del`; training windows unfolded lazily per chunk|
|**Reproducibility**|One seed (`Simulation.Seed` = 555) drives a NumPy `default_rng` and `torch.manual_seed`|
|**Persistence**|One SQLite file (WAL, `synchronous=OFF`) holding zstd-compressed NumPy blobs|
|**Platform**|Windows: `Memory` calls `kernel32`. Inference backend is chosen at start-up from `Analytics.Backends`|
|**Logging**|Modules never use `print`; each class owns one `Logger(Module, File)`|
|**Concurrency**|Single process. The only extra thread is the `Logger` worker (daemon, `SimpleQueue`). On CPU, torch uses half the cores|
|**Stage independence**|Each ML stage reads or writes its own table; dropping the table forces that stage to rebuild|
|**Normalization**|Targets and features use training-window statistics only|

### 2.2 Coding Standards

|Rule|Detail|
|---|---|
|**Naming — Classes, methods**|PascalCase; e.g. `SimulationEngine`, `Adjudicate`|
|**Naming — Private members**|`_` prefix + PascalCase, or `_` prefix + ALL-CAPS for abbreviations; e.g. `_Snapshot`, `_Log`, `_TF`|
|**Naming — Locals and parameters**|1-5 letter ALL-CAPS for abbreviations; e.g. `E`, `W`, `ATT`, `TRN`, `SCH`. Full-word names stay PascalCase|
|**Naming — Constants and keys**|PascalCase configuration keys; e.g. `Lookback`, `SessionChunk`|
|**Naming — Files, directories**|PascalCase; e.g. `Pipelines`, `Utilities`|
|**Walrus**|Used to bind a value where it is first computed and reused in the same expression|
|**Vertical compactness**|Single-condition guards and trivial assignments on one line; no redundant intermediate variables|
|**No throwaway variables**|A variable is declared only if it is read more than once or used in a non-trivial expression|
|**No redundant wrappers**|A function exists only if it is called from more than one site or isolates two layers|
|**Section headers**|Every class and major block opens with `# -------- Name -------- #`|
|**Logging**|Each class that logs owns one `Logger` member; levels `Trace`, `Step`, `Metrics`, `Warn`, `Exception`|

---

## 3. Architectural Overview

### 3.1 System Decomposition

Two entry points share one SQLite store. Dependencies point downward: pipelines use `Utilities`, which uses `Configuration`.

```
Data/*.json -> ETL -> SQLite (tables per source, Encodings, Graph)
                         |
   ML.Run: SimulationEngine -> SimulationSnapshot ----+
           AnalyticsEngine  -> Model (TCNN + ONNX) ---+--> SQLite
           Adjudicator      -> Decisions -------------+
           Dashboard (FastAPI :8080) <- manifest + evaluations
```

```mermaid
%%{init: {"theme":"neutral","flowchart":{"curve":"linear"}}}%%
flowchart TB
  P["Pipelines<br/>ETL · ML"]
  E["Engines<br/>SimulationEngine · AnalyticsEngine · TCNN · Adjudicator · Dashboard"]
  U["Utilities<br/>Logger · Timer · Memory · Loader · Database · Transforms · Summary"]
  C["Configuration<br/>one dict: every constant, schema, UI string"]
  P --> E --> U --> C
  P --> U
  classDef a fill:#ede7f6,stroke:#5e35b1,color:#1f1147
  classDef b fill:#e3f2fd,stroke:#1565c0,color:#0d2a4a
  classDef c fill:#fff3e0,stroke:#e65100,color:#4a2100
  class P a
  class E b
  class U,C c
```

_Layers; arrows point to what a layer depends on._

|Layer|Classes|Role|
|---|---|---|
|Pipeline|`ETL`, `ML`|Orchestration; each stage reads or writes its table|
|Engines|`SimulationEngine`, `AnalyticsEngine`, `TCNN`, `Adjudicator`, `Dashboard`|Domain logic|
|Utilities|`Logger`, `Timer`, `Memory`, `Loader`, `Database`, `Transforms`, `Summary`|Shared infrastructure|
|Configuration|`Configuration` dict|Every constant, schema, UI string|

### 3.2 Stage Map

|Stage|Class|Trigger|Table|
|---|---|---|---|
|Ingest and materialize|`ETL`|`py -m Pipelines.ETL`|Eight sources, `Encodings`, `Graph`|
|Simulate|`SimulationEngine`|`SimulationSnapshot` missing|`SimulationSnapshot`|
|Train, export, evaluate|`AnalyticsEngine`, `TCNN`|`Model` missing|`Model`|
|Adjudicate|`Adjudicator`|`Decisions` missing|`Decisions`|
|Serve|`Dashboard`|Always|—|

```mermaid
%%{init: {"theme":"neutral","flowchart":{"curve":"linear"}}}%%
flowchart TB
  A(["ML.Run"]) --> B["Open Database context"]
  B --> C{"SimulationSnapshot<br/>present?"}
  C -->|"no"| D["SimulationEngine<br/>build and write"]
  C -->|"yes"| E["Load snapshot"]
  D --> F{"Model present?"}
  E --> F
  F -->|"no"| G["Train · write · Load<br/>export ONNX · evaluate · predict"]
  F -->|"yes"| H["Load · session · evaluate if missing"]
  G --> I{"Decisions present?"}
  H --> I
  I -->|"no"| J["Adjudicator · write"]
  I -->|"yes"| K["Load manifest"]
  J --> L(["Dashboard.Run · 127.0.0.1:8080"])
  K --> L
  classDef s fill:#e8f5e9,stroke:#2e7d32,color:#10300f
  classDef p fill:#ede7f6,stroke:#5e35b1,color:#1f1147
  classDef d fill:#fff8e1,stroke:#f9a825,color:#4a3300
  class A,L s
  class B,D,E,G,H,J,K p
  class C,F,I d
```

_`ML.Run` flow. Backend and device are resolved earlier, in `ML.__init__`._

### 3.3 Concurrency Strategy

The only thread is the `Logger` worker. Simulation, training and adjudication are single-process. On CPU, `TCNN.Fit` sets torch to half the cores (`os.cpu_count() // 2`, at least 1). Everything else is vectorized NumPy and SciPy.

### 3.4 Inter-Stage Communication

|Producer|Consumer|Mechanism|Payload|
|---|---|---|---|
|`ETL`|`SimulationEngine`|SQLite tables read by `Database.Reader`|Statics, `Encodings`, `Graph`|
|`SimulationEngine`|`AnalyticsEngine`|`Snapshot` dict|`Encodings`, `Instances`, `Tensors`|
|`AnalyticsEngine`|`Adjudicator`, `Dashboard`|Returned dict, `Model` table|`Evaluations`, `Predictions`, `Weights`|
|`Adjudicator`|`Dashboard`|Manifest dict, `Decisions` table|Per-class decision columns|
|Any class|`Logger` worker|`SimpleQueue`|Tuple `(Module, File, Level, Message, Args, ExcInfo)`|

---

## 4. Module Design

Each class is specified as a responsibility and a function table (function, contract, implementation).

### 4.1 Utilities (`Utilities/`)

#### 4.1.1 `Configuration`

A single dict. Top-level keys: `Simulation` (seed, window, ladders, noise, MTTR, freight, mappings, services, market, maintenance, environment, seasonality), `Analytics` (backends, split, targets, paths, lookback, horizon, chunk, session chunk), `Adjudicator` (action names), `Dashboard` (zones, divisions, thresholds, HTML, CSS, JS), `Schema` and `FS`. Tuples sorted alphabetically by class, group, category or zone carry their element order in a comment.

#### 4.1.2 `Logger`

Asynchronous logger. Callers queue a tuple; one worker formats, prints and writes.

|Function|Contract|Implementation|
|---|---|---|
|`Logger(Module, File)`|Binds a tag and a target file|Creates `Logs/<File>.log` (mode `w`) once per target; the first instance starts the daemon worker and registers an `atexit` drain|
|`Trace`, `Step`, `Metrics`, `Warn`, `Exception`|Log at one level|One `put_nowait` of the tuple; `Warn` and `Exception` also capture `sys.exc_info()`|
|`_ProcessQueue`|Worker loop|Formats `%` messages by matching each specifier; ints, strs, bools and floats with float specifiers pass through, everything else goes to `_Stringify`; prints through Rich; emits to the file handler. `Warn`/`Exception` add a traceback filtered of `site-packages`, `\lib\` and `utilities.py` frames (first two and last two shown)|
|`_Stringify`|Bounded summaries|Depth limit 10; containers above 64 elements show the first 5 and last 3 with the size; arrays above 64 elements or 2 dimensions show shape, dtype and (min, mean, max); tensors, sparse matrices and functions summarized; cycle guard; floats to 5 decimals|

Line format: `dd/mm/yyyy HH:MM:SS - [Level] [Module] message`. A formatting failure prints one diagnostic line and the worker continues.

#### 4.1.3 `Timer`

|Function|Contract|Implementation|
|---|---|---|
|`Start()`|Restarts the timer|`perf_counter_ns` for both the origin and the split mark|
|`Split()`|Text of the time since the last split|Resets the split mark|
|`Elapsed()`|Text of the time since `Start()`|—|
|`_F(Ns)`|Scaled text|`≥3600 s` → `{H}H {M}M`, `≥60 s` → `{M}M {S}s`, `≥1 s` → `{:.2f}s`, `≥1 ms` → `{:.2f}ms`, otherwise `μs`|

Usable as a context manager.

#### 4.1.4 `Memory`

|Function|Contract|Implementation|
|---|---|---|
|`__init__`|Binds the Windows API|`K32GetProcessMemoryInfo` through `ctypes` into a counters structure|
|`Split()`|Signed deltas since the last call|`R` = working set (RSS), `C` = private commit|
|`Total()`|Absolute RSS and commit|Formats to B, KB, MB or GB|

#### 4.1.5 `Loader`

Rich `Progress` on the logger console: spinner, bar, M/N, percent, rate, live loss (`L`), epoch (`E`) and elapsed/remaining time. `Advance(N, L, E)` updates the fields. Transient; a context manager.

#### 4.1.6 `Database`

Context-managed SQLite access.

|Function|Contract|Implementation|
|---|---|---|
|`__enter__`|Opens the store|Creates `.Database/`; pragmas `journal_mode=WAL`, `synchronous=OFF`, `cache_size=-128000` (128 MB), `temp_store=MEMORY`, `mmap_size=1073741824` (1 GB); zstd compressor and decompressor|
|`__exit__`|Commit or roll back|Commit on success, rollback on error, then close|
|`Writer(Table, Data)`|Denest and store|`_Denest` flattens to `KEY/DTYPE/SHAPE/BYTES/BLOB` rows; `INSERT OR REPLACE` of zstd-compressed contiguous arrays; commits the table; returns `(N, N)` for `Summary`|
|`Reader(Table)`|Rebuild a table|Decompress, `frombuffer` with the stored dtype, reshape from `SHAPE`; `_Nest` rebuilds the structure. Missing table → `{}`|
|`_Denest`|Flatten|Dicts to `/`-joined keys; sparse matrices to `Data`, `Indices`, `Indptr`, `Shape`; tuples to `0..N` keys; modules and tensor dicts to a `__state_dict__` group|
|`_Nest`|Rebuild|Single-element arrays become scalars; groups with `Data/Indices/Indptr/Shape` become CSR arrays, all-digit keys become tuples, `__state_dict__` becomes tensors|
|`Size`|Text|File size in B, KB, MB or GB|

#### 4.1.7 `Transforms`

|Function|Contract|Implementation|
|---|---|---|
|`Quantize(*Args)`|Smallest safe dtype, recursively|Ints to the smallest unsigned or signed type that fits; floats to float16 below 65504, else float32; strings, bools and empty arrays untouched; object arrays raise `TypeError`; tensors to NumPy (float32/64 → float16 or float32); modules to their `state_dict`; sparse to CSR with quantized parts; dicts, tuples and lists recursed; `(Data, Shape)` reshapes; anything else raises `TypeError`|
|`Encode(*Args)`|String codes|Per string column `numpy.unique(return_inverse)` into `Forward`/`Reverse`; then remaps foreign keys from `FS` with `searchsorted` against the primary table's `Reverse`|
|`Window(*Data, K)`|Lazy training windows|Per chunk of `Chunk × K` weeks yields `unfold` views: features over `Lookback` weeks shaped `(rows, Features × Lookback)`, targets over `Horizon` weeks shaped `(rows, Targets × Horizon)`|
|`Session(...)`|ONNX Runtime session|Provider options per backend (OpenVINO device type, CUDA device 0, TensorRT engine cache, QNN HTP backend path); graph optimization disabled for OpenVINO; creation wrapped in `Nullify`|
|`Nullify()`|Silence stderr|Redirects file descriptor 2 to the null device around session creation|

#### 4.1.8 `Summary`

Compact shape string for logs: `Name [RowsR ⨯ ColsC]` per table.

---

### 4.2 ETL

`ETL.Run` executes: file read and ravel, tokenization of composite keys, string encoding, event bitmask expansion, `Quantize`, `_Materialize`, then the database write.

|Function|Contract|Implementation|
|---|---|---|
|`_Ravel(D, N)`|Columns from rows by `Schema` type|List → values plus `Offsets` (lists of dicts split per field); dict → COO sparse plus `Keys`; float, int, bool, str; a `None` in a union type becomes NaN, 0, False or empty string|
|Tokenization (in `Run`)|Split composite keys|A string column whose first value contains `-` and whose halves are both in the union of all primary keys becomes `Key\|0` and `Key\|1`|
|Encoding (in `Run`)|String codes and bitmasks|`Transforms.Encode` for all tables plus `NominatedPower`, `ServiceNames`, `TrainServices`, `TrainTypes`; event `Zones` and `Services` become one integer bitmask each (`*` = all bits)|
|`_Materialize()`|Derived statics|See below|
|Write (in `Run`)|Persist|`DROP TABLE IF EXISTS` for every owned table, then `Writer` per table (each commits on its own, OI-8)|

`_Materialize` builds:

|Table|Derived content|
|---|---|
|Stations|Loop lines by category, traffic multipliers by category, location, platforms, EPL|
|Engines|Per-class haulage tuple, ladder intervals, FOR, REKM|
|Wagons|Missing length, speed, tare weight and hotel load filled from per-design defaults; axles and max axle load from the design; non-AC capacity capped by `Axles × MaxAxleLoad − Tare`; ladder and haulage by class|
|Schedules|Day offsets (+1440 min at each clock wrap within a run); absolute arrival and departure|
|Rakes|Composition remapped to wagon-class columns (CSR)|
|Trains|Service, priority, frequency, day bitmask (`DM`), `WagonComposition` (trains × rakes @ composition), `Demand` (tare + payload × traffic multipliers)|
|Segments|Source, destination, speed limit by group, travel time (distance ÷ speed), sorted key `SK = min × N + max` with order `SO`, and per-run path index `PI`, run id `PT`, schedule position `PS`|
|Graph|Symmetric boolean sparse adjacency|
|Events|Quantized event definitions with shapes|

---

### 4.3 SimulationEngine

Constructed from the static tables; `_BuildInstances` then `_BuildTensors`. One seeded `numpy.random.Generator`.

|Function|Contract|Implementation|
|---|---|---|
|`__init__`|Builds the snapshot|Creates `{Encodings, Instances, Tensors}`, the RNG, `Timer`, `Memory` and `Transforms`; `NWeeks = years × 52`|
|`_BuildInstances()`|Fleets, freight, delays, assignments|Steps below|
|`_BuildTensors()`|Tensors|Steps below; intermediates deleted as soon as consumed|

`_BuildInstances` steps:

1. **Freight:** freight services chosen from the train types; total weekly freight runs = `Freight.Share` × passenger weekly runs; frequencies 1-7 balanced to that total.
2. **Fleets:** engines sized from weekly runs, haulage turnaround and holding shares, stabling rate and a 1.05 margin; wagons from rake compositions plus freight rake demand, times 1.20.
3. **Instance attributes:** commissioning years from Beta distributions capped by class life; kilometrage; PLC; Poisson failures; state; engine road numbers from class series; 10-digit wagon numbers with a weighted check digit (weights 1 and 3 alternating); sheds and depots; realized events from window membership and annual frequency per week; severity and block duration drawn uniformly.
4. **Freight timetables:** random walks on the CSR adjacency (hops up to 96, weighted by loop lines, avoiding an immediate return where possible), truncated at a lead distance of 200-1000 km; schedules from segment travel time at 0.6 of section speed plus loop-station detentions of 15-120 min with probability growing with distance; platforms; day masks.
5. **Delays:** priority-scaled base delay, carried through schedule slack and rake links.
6. **Assignments:** engines by nominated power class, wagons by composition class; engines above 80% weekly utilization rebalanced to engines below 40%; same-engine turnarounds add a delay cascade.

`_BuildTensors` steps:

|Step|Design|
|---|---|
|Weather|Zone rain (log of a seasonal sinusoid scaled by an AR(1) anomaly) and temperature, normalized by the training maximum|
|Seasonality|Two harmonics per zone from `Seasonality`|
|Events|Recovery curve, severity, demand-type events, notice indicator; zone and service masks|
|Demand|AR(1) zone-service shocks through `lfilter`; traffic = demand band × shock × seasonality × event load|
|Segment load|Sparse train-to-segment incidence; tonnage, gradient factor, screening, section overhead|
|Maintenance|Hazard and availability from the engine ladder with random phase per unit; wagon ladder for timetables with no engine|
|Reliability|Unplanned failure odds from hazard, weather and demand ratio; wear risk|
|Queueing|Per-weekday section queueing (ρ/(1 − ρ), ρ clipped to 0.9) and platform waiting; detention cascades|
|Context|12 static per-timetable features, standardized|
|Targets and Features|Section 4.3.1|

##### 4.3.1 Tensor Layout

Targets: Attrition (0.5 × (unplanned failure odds + wear risk)), Detention, Saturation, Utilization, clipped at mean + 3σ and standardized with training-window statistics.

|Features (34)|Content|
|---|---|
|0-3|Histories of the four targets|
|4-13|Net availability, slack-weighted detention, corridor-smoothed saturation, corridor-smoothed detention, path fog, path rain, temperature, demand shock, event load, path disruption|
|14-33|Known-ahead leads: seasonality (2), seasonal rain and fog (2), event severity (4), block hazard (4), wagon hazard (4), engine hazard (4), at 1-4 weeks|

---

### 4.4 TCNN

|Element|Design|
|---|---|
|Backbone|`Conv1d(34, 32, k3, d1)`, `Conv1d(32, 48, k3, d2)`, `Conv1d(48, 48, k3, d3)`, SiLU between, then dropout; receptive field 13 weeks collapses the time axis|
|FiLM|`Linear(12, 96)`, zero-initialized, split into scale and shift applied to the 48-channel conv state|
|Head|`Linear(48 + 34 + 2 × 4, 16)` over `[conv state, last-week features, 4-week target mean, last-week delta]`, zero-initialized|
|Persistence|`sigmoid(_G)[target] × last observed target`, repeated over the horizon, added to the output|
|Loss|Smooth L1 with per-target learned weights `_W` (mean-centred; stop-gradient regularizer)|

|Function|Contract|Implementation|
|---|---|---|
|`forward(X, C)`|`(Batch, 34 × 13)`, `(Batch, 12)` → `(Batch, 16)`|View to `(34, 13)`, conv, FiLM, concat, linear, plus persistence|
|`Fit(A, B, C)`|Train on the training weeks|Holds out the last validation weeks (32 of 218); derives batch size, learning rate, weight decay, dropout, epochs, patience, Smooth L1 beta, clip norm and plateau threshold from data volume (SRS F.4); AdamW with three parameter groups; cosine annealing plus `ReduceLROnPlateau`; trains on lazy 12-week chunks with preallocated CPU and device buffers; alternates the window offset by epoch when the stride is above 1; validates each epoch; keeps the best state; early stops; reloads the best state|
|`Predict(A, B, C, Session)`|Held-out evaluation|Runs the ONNX session in fixed batches (edge-padded), averages forecasts and actuals over the horizon, returns MASE, Concordance, Discrimination, Wasserstein and Sensitivity per target|

---

### 4.5 AnalyticsEngine

|Function|Contract|Implementation|
|---|---|---|
|`Train()`|Fit and export|Builds the TCNN, fits on the first 70% of weeks, stores the state dict, exports ONNX (opset 18, fixed batch `SessionChunk` = 4096) into the weights dict|
|`Load(Stored)`|Restore, evaluate, forecast|Loads weights, exports ONNX if missing, creates the session through `Transforms.Session`; if no stored evaluation exists, evaluates on the held-out 30% and predicts the 4 weeks after the window from the last 13 weeks, denormalized (`× σ + mean`) to one row per timetable; returns `Evaluations`, `Predictions`, `Weights`|

---

### 4.6 Adjudicator

Vectorized NumPy. Each class block writes `_Manifest[Class] = {ID, Affected, Recommendations}`; manifest resolution then decodes codes into entity, action, target, zone, division and details. Forecasts are indexed per run through `Trains.Timetable`. Thresholds S, A, D come from the target training mean plus 1.0, 1.4 and 2.1 sigma.

|Class|Block|Recommendation vector|
|---|---|---|
|A1|PLC and repeat-failure tests over engines and wagons concatenated; replacement pool = unaffected units sorted by class then PLC|`[Immediate, Replacement]`|
|A2|Forecast filter; unique per train; ordered by tariff × distance|`[2, Engine]`|
|A3|Forecast filter; unique per train|`[8, OriginStation]`|
|N1|Section load or forecast filter; speed from the mean section limit scaled by load|`[3, km/h]`|
|N2|Forecast and priority filter|`[4, OriginStation]`|
|N3|Segment screening or mean saturation; unique per undirected segment; lowest tonnage-to-capacity neighbour|`[5, Neighbour]`|
|S1|Station occupancy overlaps sorted by arrival; priority score = priority × (1 + DET) ÷ (1 + SAT); hold at the overlap station if it has loops, else the last earlier loop station|`[6, HoldStation]`|
|S2|Attach or detach count capped by EPL-based maximum and a minimum; dominant wagon class|`[7, Delta, WagonClass]`|
|S3|DET above D and not in S1; minutes = `clip(round(DET ÷ D × 10), 5, 20)`|`[9, Minutes]`|
|S4|DET above S and projected duty ≥ 540 min; last station with category code ≥ 3|`[10, Station]`|

Resolution:

|Group|Entity|Zone and division|Details|
|---|---|---|---|
|A1|Road or wagon number|Shed or depot station|`Class: X \| Shed: CODE` or `Depot: CODE`|
|N3|`A ↔ B` station codes|Source station|`Name → Name`|
|Train-level|Train number|Origin station|`Type \| Service`|

---

### 4.7 Dashboard

Renders `Configuration.Dashboard` HTML, CSS and JS once through Jinja2 with the manifest, evaluations and thresholds embedded; registers three FastAPI routes.

|Function|Contract|Implementation|
|---|---|---|
|`__init__`|Prepares payloads|Manifest arrays to lists and orjson; evaluations to orjson; builds the application|
|`_Build()`|Renders and routes|JS rendered first, then the page; `/`, `/Manifest`, `/Evaluations` return the stored bytes|
|`Run(Host, Port)`|Serves|Uvicorn on `127.0.0.1:8080`, log level error|

The JS builds the five KPI cards (band by `Thresholds`: Excellent, Marginal, Degraded), four target cards, the manifest table with category filter and pagination (20 rows), a detail panel for the selected row and the JSON export (File System Access API with download fallback). A skeleton screen shows until the first render.

---

### 4.8 ML (Orchestrator)

|Function|Contract|Implementation|
|---|---|---|
|`__init__`|Resolve backend and device|Walks `Analytics.Backends` in priority order; keeps the first framework and device that imports and reports available (torch CUDA/MPS, ONNX provider list, OpenVINO devices); falls through to CPU; resolves the torch device (DirectML if `torch_directml` imports, else CUDA, else CPU); logs framework, device, provider|
|`Run()`|Orchestrate|Inside one `Database` context: load or build the snapshot; create `AnalyticsEngine`; load or train the model (a trained model is written, then `Load` exports, evaluates and predicts and is written again); load or run the adjudicator; serve the dashboard|

---

## 5. Data Design

### 5.1 Storage Format

Every table has the columns `KEY TEXT PRIMARY KEY, DTYPE, SHAPE, BYTES, BLOB`. A nested value is flattened to a `/`-separated key. Sparse matrices become `Data`, `Indices`, `Indptr`, `Shape`; tuples become `0..N` keys; modules and tensor dicts are marked `__state_dict__`. Table list in SRS Appendix B.

### 5.2 Key Data Structures

|Structure|Layout|
|---|---|
|Encoding|`Encodings[Table][Column] = {Forward: int codes, Reverse: sorted unique strings, Position: inverse index}`|
|Segments|`SK` sorted key `min × N + max`, `SO` order, `PI` per-run path index, `PT` run id, `PS` position in schedule|
|Trains|One row per weekly run; `Timetable` maps a run to its timetable, `DM` day bitmask, `WagonComposition` sparse|
|Tensors|Features `(weeks, timetables, 34)`, Targets `(weeks, timetables, 4)`, `CTX (timetables, 12)`, plus training-window normalizations|
|Manifest|`{Class: {ID, Entity, Action, Target, Zone, Division, Details}}` of equal-length arrays|

### 5.3 Constants

|Constant|Value|Key|Meaning|
|---|---|---|---|
|`Seed`|555|`Simulation`|Master seed|
|`SimulationWindow`|(2021, 2026)|`Simulation`|6 years × 52 = 312 weeks|
|`Noise`|Weather (0.60, 0.08); persistence (0.65, 0.70); demand (0.08, 0.95)|`Simulation`|Stationary σ and AR(1) φ|
|`MTTR`|(1.0, 0.5)|`Simulation`|Weeks out of service per failure (engines, rakes)|
|`Freight`|Share 0.30, Hops 96, Lead (200, 1000) km, SF 0.6, HS 40 km, Detention (15, 120) min, Cycle 2.6 days|`Simulation`|Freight synthesis|
|`Split`|0.7|`Analytics`|Train/evaluate split by weeks|
|`Lookback`, `Horizon`|13, 4|`Analytics`|Weeks in, weeks out|
|`Chunk`, `SessionChunk`|12, 4096|`Analytics`|Training window chunk; ONNX batch|
|`Targets`|Attrition, Detention, Saturation, Utilization|`Analytics`|Forecast targets|
|`Thresholds`|(0.62, 0.48), (0.68, 0.52), (0.72, 0.58), (0.28, 0.18), (0.90, 0.80)|`Dashboard`|Excellent and Marginal per metric|

### 5.4 Log Format

Two files, `Logs/ETL.log` and `Logs/ML.log`, truncated each run. Lines interleave across classes; filter on the module tag (`ETL`, `TCNN`, `Simulation`, `Analytics`, `Adjudicator`, `Dashboard`, `ML`).

|File|Tag|Example|
|---|---|---|
|`ML.log`|`Simulation`|`… - [Metrics] [Simulation] Instances: Engine: 12235 \| Wagon: 423485 \| Train: [P: 51887 \| F: 15566] \| Station: 5689 \| …`|
|`ML.log`|`Dashboard`|`… - [Metrics] [Dashboard] Dashboard → http://127.0.0.1:8080`|
|`ML.log`|`ML`|`… - [Metrics] [ML] Framework: [onnx] \| Device: [cpu] \| Provider: [CPUExecutionProvider] \| …`|

---

## 6. Interface Design

### 6.1 Inter-Module Interfaces

Classes receive their inputs as constructor arguments (the snapshot, evaluations, predictions) and hold no global state apart from the `Logger` queue and file handles. `AnalyticsEngine` shares the snapshot's tensors without copying. `Dashboard` receives finished data and never touches the database.

### 6.2 CLI and HTTP

|Interface|Binding|
|---|---|
|CLI|`py -m Pipelines.ETL`, `py -m Pipelines.ML`|
|HTTP|Uvicorn on `127.0.0.1:8080`, log level error: `GET /`, `GET /Manifest`, `GET /Evaluations`|

### 6.3 Backend Bindings

|Framework, device|Provider|
|---|---|
|`onnx`, `tensorrt`|`TensorRTExecutionProvider` (engine cache enabled)|
|`torch`/`onnx`, `cuda`|`CUDAExecutionProvider` (device 0)|
|`torch`, `hip` / `onnx`, `rocm`|`MIGraphXExecutionProvider`|
|`qnn`, `npu`|`QnnExecutionProvider` (HTP backend)|
|`onnx`, `coreml`|`CoreMLExecutionProvider`|
|`openvino`, `cpu`/`gpu`/`npu`|`OpenVINOExecutionProvider` (device type passed)|
|`onnx`/`cpu`, `cpu`|`CPUExecutionProvider`|

DirectML is reached through `torch_directml` for the torch device. `Transforms.Session` builds the provider options per backend.

### 6.4 Environment Setup and Run Procedure

```powershell
pwsh -ExecutionPolicy Bypass -File Initialize.ps1
.\.venv\Scripts\Activate.ps1
py -m Pipelines.ETL
py -m Pipelines.ML
```

`Initialize.ps1` detects hardware, builds `.venv` and installs matching packages. After a change to `Data/` or `Configuration`, drop `SimulationSnapshot`, `Model` and `Decisions` before `Pipelines.ML` (SRS OI-7).

---

## 7. Memory Design

### 7.1 Quantization

`Transforms.Quantize` runs on every array before storage and on tensors before they enter the snapshot. Integers shrink to the smallest fitting type; floats become float16 below 65504. Trade-off: float16 keeps about three significant digits; accepted under the memory-first priority.

### 7.2 Process Memory

Tensors are built once and freed with `del` after use. Training and evaluation unfold windows lazily per 12-week chunk. Training buffers are preallocated once for the batch size, on CPU and on the device when it differs, and freed with `del` and `gc.collect()` after fitting. The last run ended at 2.19 GB commit.

### 7.3 Storage Layout

One SQLite file, 211.86 MB after a full run. WAL, 128 MB page cache, 1 GB memory map, temp store in memory. Every blob is zstd-compressed.

### 7.4 Memory Budget

|Item|Size|Basis|
|---|---|---|
|Process commit at end of run|2.19 GB|Measured|
|Snapshot on disk|211.86 MB|Measured|
|Features tensor|about 329 MB|Computed, float16|
|Targets tensor|about 39 MB|Computed, float16|
|Training input buffer|about 7 MB|Computed, batch 4096 × 442 × 4 B|

---

## 8. Error Handling Strategy

|Scenario|Handling|
|---|---|
|Missing table on read|`Database.Reader` returns `{}` (`OperationalError`) and the stage rebuilds|
|Any other read or write failure|Raised as `RuntimeError` naming the table; the context manager rolls back|
|Backend import or provider missing|`ML.__init__` skips it and falls through to CPU|
|Log formatting failure|The worker prints a one-line diagnostic and continues|
|Object-dtype array|`Quantize` raises `TypeError` (object leak guard)|
|Unsupported type to quantize|`TypeError` with type and value|
|Divisions and normalizations|Denominators clamped with `maximum(..., 1e-8)` throughout|
|ONNX stderr noise|Suppressed with `Transforms.Nullify` around session creation|
|Empty decision class|The class block is skipped; no manifest entry is written|
|ETL interrupted mid-write|Tables already rewritten stay; the rest are missing or old (SRS OI-8); rerun ETL|
|Non-Windows start|`Memory` fails on `ctypes.windll` (SRS OI-2)|

---

## 9. Build Configuration

`Initialize.ps1` detects hardware, builds `.venv` and installs matching packages; dependencies are pinned in `pyproject.toml` and `uv.lock`. To force a rebuild of a stage, drop `SimulationSnapshot`, `Model` or `Decisions`.

|Component|Role|
|---|---|
|NumPy, SciPy|Simulation, sparse algebra, adjudication|
|PyTorch|TCNN training|
|ONNX Runtime (plus provider packages)|Inference and evaluation|
|orjson, zstandard|Serialization and compression|
|Rich|Logger console and progress|
|FastAPI, Uvicorn, Jinja2|Dashboard|

---

## Appendix A: Class Index

|Class|File|Role|
|---|---|---|
|`ETL`|`Pipelines/ETL.py`|Ingest and materialize statics|
|`TCNN`|`Pipelines/ML.py`|Model, `Fit`, `Predict`|
|`SimulationEngine`|`Pipelines/ML.py`|Instances and tensors|
|`AnalyticsEngine`|`Pipelines/ML.py`|Train, load, evaluate, predict|
|`Adjudicator`|`Pipelines/ML.py`|Decision manifest|
|`Dashboard`|`Pipelines/ML.py`|FastAPI app|
|`ML`|`Pipelines/ML.py`|Orchestrator and backend resolution|
|`Logger`, `Timer`, `Memory`, `Loader`, `Database`, `Transforms`, `Summary`|`Utilities/Utilities.py`|Shared infrastructure|

`Utilities/Configuration.py` defines the `Configuration` dict and no class.

---

## Appendix B: File Tree

```
Agradrishti/
├── Initialize.ps1
├── pyproject.toml
├── uv.lock
├── Data/
├── Pipelines/
│   ├── ETL.py
│   └── ML.py
├── Utilities/
│   ├── Configuration.py
│   └── Utilities.py
├── Documentation/
│   ├── SRS.md
│   └── SDD.md
├── Logs/
└── .Database/Database
```

---

**Document Status:** Approved **Maintained By:** Aryan
