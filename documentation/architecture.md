# Architecture

> **Project:** Big Data Systems – Practical Implementation of Big Data Technologies  
> **Student:** Sanskar Metri · **USN:** 1MS24CI106  
> **Department:** CSE (AI & ML), Section B · **College:** M. S. Ramaiah Institute of Technology

This document explains how the five activities, the FastAPI backend, the React
dashboard, Docker services and the evidence pipeline fit together.

---

## 1. High-level architecture

```mermaid
flowchart LR
    subgraph Data["Datasets and generators"]
        D1["Supermarket sales CSVs<br/>6,000 orders + 450 customers"]
        D2["Traffic event simulator<br/>2,000 events"]
        D3["Patient vitals simulator<br/>12,000 readings"]
        D4["Product catalogue generator<br/>300 products"]
        D5["Web access logs<br/>10,000 lines"]
    end

    subgraph Activities["Five activity implementations"]
        A1["Activity 1<br/>HiveQL on DuckDB<br/>SIMULATED"]
        A2["Activity 2<br/>Kafka producer + consumer<br/>REAL_KAFKA"]
        A3["Activity 3<br/>Flink-style event-time windows<br/>SIMULATED"]
        A4["Activity 4<br/>MongoDB CRUD + aggregations<br/>REAL_MONGODB"]
        A5["Activity 5<br/>Multiprocessing MapReduce<br/>SIMULATED"]
    end

    subgraph Results["Results-as-files contract"]
        R["Activity_*/results/*.json + *.csv"]
    end

    subgraph Services["Optional real services (Docker)"]
        K["Apache Kafka 3.9<br/>localhost:9092"]
        M["MongoDB 7.0<br/>localhost:27017"]
    end

    subgraph App["Dashboard"]
        B["FastAPI backend<br/>read-only result API"]
        F["React 18 + Vite + Recharts<br/>localhost:5173"]
    end

    D1 --> A1
    D2 --> A2
    D3 --> A3
    D4 --> A4
    D5 --> A5

    A2 <--> K
    A4 <--> M

    A1 --> R
    A2 --> R
    A3 --> R
    A4 --> R
    A5 --> R

    R --> B
    B -->|"/api/*"| F
```

The activities are **independent Python programs**. They do not import each
other. They communicate with the dashboard only through JSON/CSV files written
to their own `results/` directories.

---

## 2. End-to-end data flow

```mermaid
flowchart TD
    G["Generator / source script"] --> X["Activity program"]
    X --> V{"Real service reachable?"}
    V -->|"Yes"| REAL["Execute against Kafka or MongoDB"]
    V -->|"No"| SIM["Run labelled local simulation"]
    REAL --> J["results/*.json<br/>mode = REAL_*"]
    SIM --> J2["results/*.json<br/>mode = SIMULATED"]
    J --> L["backend/services/loader.py"]
    J2 --> L
    L --> API["FastAPI routers"]
    API --> UI["React pages + Recharts charts"]
    X --> EV["evidence/execution_runs/&lt;run-id&gt;/"]
    EV --> ST["evidence/execution_status.json"]
```

Every result document records:

- `mode` — `REAL_KAFKA`, `REAL_MONGODB`, or `SIMULATED`;
- `mode_detail` — a human-readable explanation;
- `generated_at` — timestamp of the run;
- activity-specific metrics and rows.

The dashboard displays that mode as a badge, so a local simulation is never
presented as a distributed deployment.

---

## 3. Values-as-files contract

Each activity writes a self-describing JSON report:

| Activity | Primary result file | Additional artefacts |
|---|---|---|
| 1 – Hive | `Activity_1_Hive/results/hive_results.json` | `Q1..Q9` CSVs, `revenue_by_channel/000000_0.csv`, `execution_log.txt` |
| 2 – Kafka | `Activity_2_Kafka/results/stream_results.json` | `producer_stats.json`, window/segment CSVs, topic JSONL |
| 3 – Flink | `Activity_3_Flink/results/flink_results.json` | `alerts.json`, `alerts.csv`, `window_stats.csv`, patient stream |
| 4 – MongoDB | `Activity_4_MongoDB/results/product_catalogue_results.json` | `product_documents.json`, legacy patient results |
| 5 – Cloud | `Activity_5_Cloud_Analytics/results/analytics_results.json` | `top_pages.csv`, `hourly_traffic.csv`, `mapreduce_intermediate_sample.json` |

The backend only **reads** these files. It never recomputes an activity result.
A missing file produces a `not_run` response with the exact command needed to
generate it, instead of an empty chart or a fabricated value.

---

## 4. Activity execution models

### 4.1 Hive (Activity 1) — simulated HiveQL

```mermaid
flowchart LR
    H["sales_analysis.hql<br/>16 statements"] --> S["hive_simulator.py"]
    S --> P["Statement splitter<br/>+ classifier"]
    P --> T["HiveQL → ANSI SQL<br/>translator"]
    T --> D["Embedded DuckDB"]
    D --> O["9 query result sets<br/>90 rows total"]
```

- The `.hql` file is authentic HiveQL: external tables, `GROUP BY`, a
  star-schema join, `RANK() OVER`, and `INSERT OVERWRITE DIRECTORY`.
- No Hadoop/Hive cluster is used. The simulator maps warehouse `LOCATION`
  paths to local CSVs and executes translated SQL in DuckDB.
- `--real` requires a HiveServer2 endpoint and `pyhive`; it is not used by the
  submitted run.

### 4.2 Kafka (Activity 2) — real broker

```mermaid
sequenceDiagram
    participant Sim as traffic_simulator.py
    participant Prod as producer.py
    participant Kafka as Kafka topic
    participant Cons as consumer.py
    participant Out as results/stream_results.json

    Sim->>Prod: 2,000 event-time ordered events
    Prod->>Kafka: publish JSON messages
    Kafka-->>Cons: consume messages
    Cons->>Cons: 60-second tumbling windows
    Cons->>Cons: per-segment statistics + incident detection
    Cons->>Out: write report + CSVs
```

- Docker Compose starts `apache/kafka:3.9.0` as `bdp-kafka` on
  `localhost:9092`.
- The producer and consumer are separate processes. The submitted run created
  a fresh topic, published 2,000 events, consumed 2,000 events, and recorded
  broker metadata from `KafkaAdminClient.describe_cluster()`.
- A file-backed fallback exists for environments without Docker and is
  explicitly labelled `SIMULATED`.

### 4.3 Flink (Activity 3) — simulated DataStream semantics

```mermaid
flowchart LR
    S["patient_simulator.py<br/>12,000 readings"] --> K["keyBy(patient_id)"]
    K --> W["Event-time tumbling window<br/>60 seconds"]
    W --> WM["Watermark = max event time seen"]
    WM --> A["Stateful alert function<br/>per patient"]
    A --> E["Merge consecutive alerts<br/>into clinical episodes"]
    E --> R["flink_results.json<br/>alerts.json / .csv"]
```

- Mirrors Flink's `keyBy` → window → watermark → keyed state model in-process.
- No Flink cluster, checkpointing or state backend is used.
- The incomplete `--real` PyFlink submission path is disabled with an explicit
  error rather than producing a misleading report.

### 4.4 MongoDB (Activity 4) — real server

```mermaid
flowchart TD
    P["models/product.py<br/>300 deterministic products"] --> I["Insert in batches<br/>JSON-schema validation"]
    I --> CRUD["Read / update / delete / upsert"]
    CRUD --> IDX["4 indexes<br/>sku_unique, category_price, brand, status"]
    IDX --> AGG["4 aggregation pipelines<br/>$group / $bucket"]
    AGG --> R["product_catalogue_results.json"]
```

- Docker Compose starts `mongo:7.0` as `bdp-mongo` on
  `localhost:27017`.
- The submitted run used MongoDB 7.0.45 and records the actual server version.
- Four aggregation pipelines: category averages, inventory by brand, warehouse
  distribution, and price buckets.
- A `mongomock` fallback exists for machines without MongoDB and records
  `SIMULATED` if used; the submitted run records `REAL_MONGODB`.

### 4.5 Cloud analytics (Activity 5) — MapReduce model

```mermaid
flowchart LR
    L["10,000 raw access-log lines"] --> P["log_processor.py<br/>parse + normalise"]
    P --> C["parsed_logs.csv"]
    C --> S["4 input splits"]
    S --> M1["map worker 1"]
    S --> M2["map worker 2"]
    S --> M3["map worker 3"]
    S --> M4["map worker 4"]
    M1 --> SH["Shuffle<br/>group by key"]
    M2 --> SH
    M3 --> SH
    M4 --> SH
    SH --> RD["Reduce<br/>counters and sums"]
    RD --> R["analytics_results.json<br/>CSV reports"]
```

- Implements the Map → Shuffle → Reduce programming model with Python
  `multiprocessing`.
- Emits 105,735 intermediate pairs from 10,000 parsed requests.
- No Hadoop, YARN or Spark cluster is involved; the report states this
  explicitly.

---

## 5. Backend (FastAPI)

| Component | File | Responsibility |
|---|---|---|
| App factory / CORS / SPA serving | `backend/main.py` | Registers routers, health and overview endpoints, optionally serves `frontend/dist` |
| Configuration | `backend/config.py` | Resolves project paths and environment variables; loads `.env` if present |
| Result loader | `backend/services/loader.py` | Reads JSON/CSV artefacts and returns `not_run` for missing results |
| Activity routers | `backend/routers/*.py` | Expose full results, summaries, lists and chart endpoints |

Main endpoint families:

```text
/api/overview
/api/hive            /api/hive/summary        /api/hive/queries
/api/kafka           /api/kafka/windows       /api/kafka/incidents
/api/flink           /api/flink/alerts        /api/flink/windows
/api/mongo           /api/mongo/catalogue     /api/mongo/catalogue/chart/<name>
/api/analytics       /api/analytics/hourly    /api/analytics/mapreduce
/api/cloud           (alias for /api/analytics)
```

`GET /docs` exposes the generated OpenAPI documentation.

---

## 6. Frontend (React + Vite + Recharts)

| Layer | Files | Responsibility |
|---|---|---|
| Routing / shell | `frontend/App.jsx` | Responsive sidebar, skip link, mobile drawer and six routes |
| Top bar | `frontend/src/components/Topbar.jsx` | Page context, API health status and repository link |
| Pages | `frontend/src/pages/*.jsx` | Overview plus one page per activity |
| Charts | `frontend/src/charts/*.jsx` | Recharts wrappers with empty states and accessible labels |
| Components | `frontend/src/components/*.jsx` | `PageHeader`, `ModeBanner`, `StatCard`, `DataTable`, `Loader`, `SectionCard`, `Icon` |
| API client | `frontend/src/api/client.js` | Axios calls to `/api`, configurable production base URL |
| Design system | `frontend/src/index.css` | Tokens, layout, responsive breakpoints and state styling |

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`, so the browser
uses a single origin and no CORS configuration is needed during development.

---

## 7. Docker services

`docker-compose.yml` defines:

| Service | Image | Port | Purpose |
|---|---|---|---|
| `kafka` | `apache/kafka:3.9.0` | `9092` | Real Kafka broker for Activity 2 |
| `mongo` | `mongo:7.0` | `27017` | Real MongoDB server for Activity 4 |
| `flink-jobmanager` | `flink:1.20` | `8081` | Optional `bigdata` profile; not used by the submitted Flink simulation |
| `flink-taskmanager` | `flink:1.20` | — | Optional `bigdata` profile |
| `hiveserver` | `trinodb/trino:435` | `8080` | Optional Hive-compatible SQL endpoint; not used by the submitted Hive run |

The default demonstration only needs `kafka` and `mongo`.

---

## 8. Evidence pipeline

`./run_activity.sh <n>` delegates to `scripts/execution/run_activity.py`, which:

1. checks dependencies and optionally starts Kafka/MongoDB;
2. regenerates the deterministic dataset;
3. runs the existing activity program unchanged;
4. validates the result against the project benchmark;
5. writes a timestamped run directory under `evidence/execution_runs/`;
6. updates `evidence/execution_status.json` and `evidence/latest/`.

Each run directory contains `execution.log`, `results.txt`, `summary.json`,
`.status`, `.done` (on success), `previous_results/` and optional screenshots.

A failed activity returns a nonzero exit code, writes `.status=1`, does **not**
create `.done`, and leaves earlier successful evidence untouched.

---

## 9. Repository layout

The working project uses top-level `Activity_*` directories rather than an
`activities/` wrapper. This is intentional: the activity programs, the
evidence runner, the backend configuration and the report builder all reference
those paths. Moving them would break working references, so the existing layout
is preserved and documented.

```text
BigData_Systems_Project/
├── Activity_1_Hive/ ... Activity_5_Cloud_Analytics/
├── backend/                 FastAPI read API
├── frontend/                React + Vite + Recharts dashboard
├── scripts/                 runner + screenshot helpers
├── tests/                   30 pytest tests
├── screenshots/             genuine dashboard and activity captures
├── evidence/                selected execution runs, logs and status
├── documentation/           setup, execution, architecture, results, report
├── docker-compose.yml
├── run_activity.sh
├── requirements.txt
└── README.md
```

---

## 10. Failure handling and accuracy guarantees

- **Missing result** → API returns `not_run`; UI shows the command to run.
- **Partial Hive failure** → failed statement is isolated and listed; the run
  is not presented as fully successful.
- **Kafka broker unavailable** → producer fails honestly instead of silently
  switching modes.
- **MongoDB unavailable** → the workload either fails or records `SIMULATED`
  when the fallback is explicitly requested.
- **Flink/Spark `--real` paths** → disabled with a clear error rather than
  emitting an empty report.
- **Report generation** → numbers are read from the result JSONs; screenshots
  are embedded only when the genuine files exist.

The project never claims that AWS, Azure, GCP, Hadoop or a real Flink cluster
was deployed. The only real distributed services used are the local Docker
Kafka broker and MongoDB server.

---

## 11. Deployment topology (prepared, not executed)

The repository includes configuration for a read-only hosted demo, but no public
deployment has been performed.

```mermaid
flowchart LR
    U["Reviewer browser"] --> V["Vercel<br/>React + Vite build"]
    V -->|"HTTPS · VITE_API_BASE_URL"| R["Render<br/>FastAPI read API"]
    R --> F["Committed result JSON<br/>evidence/execution_status.json"]
    A["Local activities<br/>Kafka / MongoDB Docker"] -.->|"results committed"| F
```

- **Frontend:** Vercel, root directory `frontend`, Vite preset, SPA rewrite.
- **Backend:** Render blueprint in `render.yaml`, health check at `/api/health`.
- **CORS:** explicit allow-list from `CORS_ORIGINS`; no wildcard.
- **Boundary:** hosted infrastructure serves stored results only. It does not
  run Kafka, MongoDB or any activity.
- **Status:** prepared; manual authorization is required before deployment. See
  [deployment.md](deployment.md).

The API exposes `loaded_at` separately from `data_as_of` so the dashboard can
distinguish when the files were read from when the evidence run finished.

---

## 12. Dashboard design and accessibility

The frontend is a read-only evidence explorer with a persistent desktop sidebar
and a mobile drawer.

| Concern | Implementation |
|---|---|
| Navigation | React Router; `NavLink` supplies active state and `aria-current` |
| Visual identity | Dark navy surface, cyan/blue accents, SVG brand banner and logo |
| Responsive layout | Sidebar drawer below 980 px; single-column activity cards below 700 px |
| Loading | Skeleton blocks with a status role |
| Errors | Actionable error box with API/result guidance and retry |
| Empty data | Explicit `not_run` page with the command needed to generate results |
| Charts | Recharts with accessible labels; empty states when a series has no rows |
| Tables | Scope attributes, optional captions and horizontal overflow handling |
| Motion | `prefers-reduced-motion` disables transitions and skeleton animation |
| Keyboard | Skip link, visible focus rings, button-based query accordions |
| Provenance | Stored-evidence badges and a real/simulated legend on the overview |

The design deliberately uses the existing API shape. A visual redesign did not
change endpoint paths, result JSON or the real/simulated disclosures.

---

## 13. Related documents

- [API reference](api.md)
- [Deployment](deployment.md)
- [Performance](performance.md)
- [Troubleshooting](troubleshooting.md)
- [Roadmap](roadmap.md)
- [Technical decisions](technical_decisions.md)
