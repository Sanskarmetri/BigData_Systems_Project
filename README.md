# Big Data Systems — Five Practical Activities with a Unified Dashboard

**Student:** Sanskar Metri · **USN:** 1MS24CI106  
**Department:** Computer Science and Engineering (Artificial Intelligence & Machine Learning), Section B  
**Institution:** M. S. Ramaiah Institute of Technology, Bengaluru  
**Course:** Big Data Systems (CI52) · **Academic year:** 2026–2027  
**Repository:** [github.com/Sanskarmetri/BigData_Systems_Project](https://github.com/Sanskarmetri/BigData_Systems_Project)

A reproducible, evidence-backed implementation of five big-data paradigms — batch
analytics, real-time messaging, stateful stream processing, document databases and
distributed log analysis — presented through one React + FastAPI dashboard.

> **Honesty rule:** every activity records its execution mode in its result JSON.
> `REAL_KAFKA` and `REAL_MONGODB` mean a real Docker service was used.
> `SIMULATED` means the processing model was implemented locally and is labelled
> as a simulation. No Hadoop, AWS, Azure, GCP or real Flink cluster deployment is
> claimed anywhere in this repository.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Kafka](https://img.shields.io/badge/Kafka-3.9-231F20?logo=apachekafka)
![MongoDB](https://img.shields.io/badge/MongoDB-7.0-47A248?logo=mongodb&logoColor=white)
![Tests](https://img.shields.io/badge/tests-30%20passed-success)
![License](https://img.shields.io/badge/license-MIT-blue)

---

## 1. What this project demonstrates

| # | Activity | Technology | Execution mode | Headline result |
|---|---|---|---|---|
| 1 | Supermarket sales analysis | Apache Hive / HiveQL executed through an embedded DuckDB translation layer | `SIMULATED` | 9 queries · 90 result rows · 0 failures |
| 2 | Real-time traffic monitoring | Apache Kafka 3.9 broker + `kafka-python` producer/consumer | `REAL_KAFKA` | 2,000 events produced and consumed · 100 windows · 34 incidents |
| 3 | Patient vitals monitoring | Flink DataStream semantics: `keyBy` → event-time windows → watermarks → keyed alerts | `SIMULATED` | 12,000 events · 1,000 windows · 179 alerts · 8 episodes |
| 4 | E-commerce product catalogue | MongoDB 7.0 + PyMongo CRUD, validation, indexes and aggregation | `REAL_MONGODB` | 300 products · 4 indexes · 4 aggregation pipelines |
| 5 | Cloud server-log analytics | Local multiprocessing MapReduce (map → shuffle → reduce) | `SIMULATED` | 10,000 logs · 105,735 intermediate pairs · 1 suspicious IP |

**What is genuinely real:** a single-node Apache Kafka broker and a single-node
MongoDB server, both started with Docker Compose on the local machine.

**What is simulated:** HiveQL execution on DuckDB instead of Hadoop/Hive, Flink
DataStream semantics emulated in Python instead of a Flink cluster, and the
MapReduce model implemented with local Python worker processes instead of
Hadoop/YARN/Spark.

---

## 2. Architecture

```mermaid
flowchart LR
    subgraph Sources["Deterministic data sources"]
        S1["Supermarket CSVs<br/>6,000 orders + 450 customers"]
        S2["Traffic event generator<br/>2,000 events"]
        S3["Patient vitals generator<br/>12,000 readings"]
        S4["Product catalogue generator<br/>300 products"]
        S5["Web access logs<br/>10,000 lines"]
    end

    subgraph Activities["Five independent activities"]
        A1["Activity 1<br/>HiveQL on DuckDB<br/>SIMULATED"]
        A2["Activity 2<br/>Kafka producer + consumer<br/>REAL_KAFKA"]
        A3["Activity 3<br/>Flink-style windows<br/>SIMULATED"]
        A4["Activity 4<br/>MongoDB CRUD + aggregation<br/>REAL_MONGODB"]
        A5["Activity 5<br/>Multiprocessing MapReduce<br/>SIMULATED"]
    end

    subgraph Services["Local Docker services"]
        K["Apache Kafka 3.9<br/>localhost:9092"]
        M["MongoDB 7.0<br/>localhost:27017"]
    end

    subgraph Contract["Results-as-files contract"]
        R["Activity_*/results/*.json + *.csv"]
    end

    subgraph Dashboard["Presentation layer"]
        B["FastAPI read API<br/>127.0.0.1:8000"]
        F["React 18 + Vite + Recharts<br/>localhost:5173"]
    end

    S1 --> A1
    S2 --> A2
    S3 --> A3
    S4 --> A4
    S5 --> A5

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

The five activities are independent Python programs. They never import each
other. The dashboard is a **read-only presentation layer**: it reads the JSON and
CSV artefacts and does not recompute any metric. A missing result produces a
`not_run` response with the command needed to generate it.

```mermaid
flowchart TD
    G["Generator / source script"] --> X["Activity program"]
    X --> V{"Real service reachable?"}
    V -->|"Yes"| REAL["Execute against Kafka or MongoDB"]
    V -->|"No"| SIM["Run a clearly-labelled local simulation"]
    REAL --> J["results/*.json<br/>mode = REAL_*"]
    SIM --> J2["results/*.json<br/>mode = SIMULATED"]
    J --> L["FastAPI result loader"]
    J2 --> L
    L --> API["Activity routers"]
    API --> UI["React pages + Recharts"]
    X --> EV["evidence/execution_runs/<run-id>/"]
    EV --> ST["evidence/execution_status.json"]
```

Full design notes: [`documentation/architecture.md`](documentation/architecture.md).

---

## 3. Dashboard preview

| Overview | Hive sales |
|---|---|
| ![Dashboard overview](screenshots/01_overview.png) | ![Hive sales page](screenshots/02_activity1_hive_sales.png) |
| **Kafka traffic** | **Flink patients** |
| ![Kafka traffic page](screenshots/03_activity2_kafka_traffic.png) | ![Flink patients page](screenshots/04_activity3_flink_patients.png) |
| **MongoDB catalogue** | **Cloud log analytics** |
| ![MongoDB catalogue page](screenshots/05_activity4_mongodb_records.png) | ![Cloud analytics page](screenshots/06_activity5_cloud_analytics.png) |

Additional genuine terminal and dataset captures are in
[`screenshots/`](screenshots/), including evidence for each activity
(`A1_*`, `A2_*`, `A4_*`, `A5_*`).

---

## 4. Verified results

These values are read directly from the result JSON produced by the latest
successful evidence run (2 December 2026). The central status file is
[`evidence/execution_status.json`](evidence/execution_status.json).

| Activity | Verified result | Latest run |
|---|---|---|
| **1 · Hive** | 6,000 orders + 450 customers · 9 queries · 90 result rows · 0 failures · 11.942 ms total query time | `20261202_123235_32680` |
| **2 · Kafka** | 2,000 produced / 2,000 consumed · 100 windows · 10 segments · 34 incidents · 6,536.6 events/s produce · 322.3 events/s consume · cluster `5L6g3nShT-eMCtK--X86sw` | `20261202_122958_32619` |
| **3 · Flink** | 12,000 events · 1,000 closed windows · 179 alerts (117 warning / 62 critical) · 8 clinical episodes · 15.45 ms | `20261202_122014_32320` |
| **4 · MongoDB** | 300 inserted · 301 live after upsert · 15 `update_many` + 1 `update_one` · 0 deletes · 4 indexes · 4 aggregations · MongoDB 7.0.45 · 45.5 ms | `20261202_122014_32320` |
| **5 · Cloud** | 10,000 logs · 105,735 intermediate pairs · 4 mappers · 995 errors (9.95%) · 119 unique IPs · 1.508 GB served · 1 anomaly `203.0.113.66` · 37.08 ms | `20261202_122317_32467` |

The MongoDB live count is **301** because the workload deliberately performs an
upsert for a SKU not present in the initial 300 documents. That is expected
behaviour, not a duplicate.

Detailed results, commands and evidence links:
[`documentation/results.md`](documentation/results.md).

---

## 5. Repository structure

```text
BigData_Systems_Project/
├── Activity_1_Hive/             HiveQL script, generator, simulator, data, results
├── Activity_2_Kafka/            traffic simulator, producer, consumer, results
├── Activity_3_Flink/            patient simulator, Flink-style processor, results
├── Activity_4_MongoDB/          product catalogue workload, schema, results
├── Activity_5_Cloud_Analytics/  log generator, parser, MapReduce pipeline, results
├── backend/                     FastAPI read API (routers, loader, config)
├── frontend/                    React 18 + Vite + Recharts dashboard
├── documentation/               Architecture, guides, activity details, audit, report
├── evidence/                    Selected execution runs, transcripts, central status
├── screenshots/                 Genuine terminal/dashboard captures
├── scripts/                     One-command runner and helper utilities
├── tests/                       pytest suite (30 tests)
├── datasets/                    Dataset catalogue
├── docker-compose.yml           Kafka + MongoDB (optional that engine profiles)
├── requirements.txt             Shared Python environment
├── run_activity.sh              Authoritative one-command runner
├── DEMO_COMMANDS.md             Copy/paste demonstration sequence
└── README.md
```

The top-level `Activity_*` layout is intentional: the activity programs, runner,
backend configuration and report builder all reference those paths.

---

## 6. Quick start

### Prerequisites

| Tool | Minimum | Notes |
|---|---|---|
| Python | 3.10+ | Tested with Python 3.13 |
| Node.js | 18+ | Tested with Node 26 and npm 11 |
| Docker Desktop | Optional | Required only for the real Kafka and MongoDB runs |
| Git | Any recent version | Clone and version control |

### Setup

```bash
git clone https://github.com/Sanskarmetri/BigData_Systems_Project.git
cd BigData_Systems_Project

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

cd frontend && npm install && cd ..
```

### Start the real services (Activities 2 and 4)

```bash
docker compose up -d kafka mongo
docker compose ps
```

Expected containers:

```text
bdp-kafka    apache/kafka:3.9.0    Up (healthy)
bdp-mongo    mongo:7.0             Up (healthy)
```

A locally installed MongoDB on `127.0.0.1:27017` also works for Activity 4.
Activity 2 needs the Docker broker for a real run.

### Run all five activities

```bash
./run_activity.sh all
./run_activity.sh status
```

Or run one activity at a time:

```bash
./run_activity.sh 1        # Hive / HiveQL
./run_activity.sh 2        # Kafka (real broker)
./run_activity.sh 3        # Flink-style patient monitoring
./run_activity.sh 4        # MongoDB (real server)
./run_activity.sh 5        # Cloud log analytics
```

A successful run exits `0` and creates `.done`. A failed run exits nonzero,
writes `.status=1`, does not create `.done`, and leaves earlier successful
evidence untouched.

### Start the dashboard

Backend (first terminal):

```bash
source .venv/bin/activate
API_HOST=127.0.0.1 API_PORT=8000 python -m uvicorn backend.main:app \
    --reload --host 127.0.0.1 --port 8000
```

Frontend (second terminal):

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **<http://127.0.0.1:5173>**. Useful endpoints:

| URL | What |
|---|---|
| <http://127.0.0.1:5173> | Dashboard (overview + five activity pages) |
| <http://127.0.0.1:8000/docs> | OpenAPI documentation |
| <http://127.0.0.1:8000/api/overview> | JSON status of all five activities |
| <http://127.0.0.1:8000/api/health> | Health check |

---

## 7. Tests and validation

```bash
source .venv/bin/activate
python -m pytest tests/ -q
```

Verified result on the submitted project:

```text
30 passed, 1 warning in 0.20s
```

The suite covers:

- pure functions from all five activities (parsers, translators, classifiers,
  aggregators);
- the committed result artefacts and benchmark values;
- FastAPI endpoints, `not_run` handling, projections and chart transforms;
- mode disclosure and report consistency.

Additional validation performed for this repository:

```text
docker compose config      # valid
npm run build              # 725 modules transformed, build succeeded
```

---

## 8. Evidence and reproducibility

Every execution is preserved under a timestamped directory:

```text
evidence/execution_runs/<run-id>/<Activity>/
├── execution.log          full terminal transcript
├── results.txt            human-readable validation table and metrics
├── summary.json           machine-readable checks, mode and paths
├── .status                0 = success, 1 = failure
├── .done                  present only on success
├── previous_results/      results from before this run
└── screenshots/           Terminal captures when available
```

`evidence/latest/<Activity>/` links to the newest successful run, and
[`evidence/execution_status.json`](evidence/execution_status.json) is the central
status table used by `./run_activity.sh status`.

The GitHub repository publishes the latest successful evidence run for each
activity. Older duplicate runs remain on disk but are intentionally excluded
from Git. See [`evidence/README.md`](evidence/README.md).

---

## 9. Documentation

| Document | Contents |
|---|---|
| [Project overview](documentation/project_overview.md) | Objectives, scope, deliverables and success criteria |
| [Architecture](documentation/architecture.md) | High-level design, data flow, per-activity execution models, backend and frontend |
| [Activity details](documentation/activity_details.md) | What/why/problem/architecture/implementation/dataset/results/limitations/conclusion for all five activities |
| [Results](documentation/results.md) | Verified metrics, run IDs, evidence paths and validation commands |
| [Setup guide](documentation/setup_guide.md) | Fresh-clone setup on macOS/Linux |
| [Execution guide](documentation/execution_guide.md) | One-command and direct execution, expected output, evidence layout |
| [Project audit](documentation/project_audit.md) | Repository audit, exclusions, secret scan and validation checklist |
| [References](documentation/References.md) | Source literature and official documentation |
| [Final report (PDF)](documentation/Big_Data_Systems_Final_Report.pdf) | Complete generated project report |
| [Final report (DOCX)](documentation/Big_Data_Systems_Final_Report.docx) | Editable report source |
| [Demo commands](DEMO_COMMANDS.md) | Copy/paste demonstration sequence |

---

## 10. Scope and limitations

- The project runs on one laptop; it is **not** a production or multi-node
  cluster deployment.
- Kafka and MongoDB are single-node Docker services with no authentication or
  TLS, suitable only for a local academic demonstration.
- Hive, Flink and MapReduce activities demonstrate the programming models, not
  the operational behaviour of a distributed cluster.
- Datasets are synthetic and deterministic, so results are reproducible.
- Timings vary slightly between machines; correctness checks and headline
  counts are stable.
- The dashboard is read-only; activities are executed from the command line.

No AWS, Azure, GCP, Hadoop or real Flink cluster is used. The only real
distributed services are the local Docker Kafka broker and MongoDB server.

---

## 11. Rebuilding the final report

```bash
source .venv/bin/activate
python documentation/build_final_report.py
python documentation/build_final_pdf.py
```

Outputs:

```text
documentation/Big_Data_Systems_Final_Report.docx
documentation/Big_Data_Systems_Final_Report.pdf
```

The builder reads the current result JSONs, recalculates every figure, and
embeds the genuine screenshots from `screenshots/`. Regenerate it after any
activity run or screenshot capture.

---

## 12. License

Released under the [MIT License](LICENSE).

---

**Author:** Sanskar Metri · **USN:** 1MS24CI106  
**Course:** Big Data Systems (CI52) · **Institution:** M. S. Ramaiah Institute of Technology
