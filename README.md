<p align="center">
  <img src="assets/brand/banner.svg" alt="Big Data Systems — five pipelines, one evidence-backed dashboard" width="100%">
</p>

<h1 align="center">Big Data Systems</h1>

<p align="center">
  <a href="assets/brand/logo.svg"><img src="assets/brand/logo.svg" alt="Big Data Systems logo" width="62"></a>
</p>

<p align="center">
  <strong>Five big-data paradigms, implemented and evidenced on one laptop.</strong><br>
  Batch SQL · real-time messaging · stateful stream processing · document databases · distributed log analysis
</p>

<p align="center">
  <a href="https://github.com/Sanskarmetri/BigData_Systems_Project/actions/workflows/ci.yml"><img src="https://github.com/Sanskarmetri/BigData_Systems_Project/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black" alt="React 18">
  <img src="https://img.shields.io/badge/Kafka-3.9-231F20?logo=apachekafka" alt="Apache Kafka 3.9">
  <img src="https://img.shields.io/badge/MongoDB-7.0-47A248?logo=mongodb&logoColor=white" alt="MongoDB 7.0">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License"></a>
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#five-pipelines">Activities</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#dashboard">Dashboard</a> ·
  <a href="#verified-results">Results</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#documentation">Docs</a> ·
  <a href="#roadmap">Roadmap</a>
</p>

---

## Overview

This is a complete **Big Data Systems (CI52)** implementation portfolio by
**Sanskar Metri** at M. S. Ramaiah Institute of Technology. It demonstrates five
core data-processing models through independent Python activities and a unified
React + FastAPI evidence explorer.

> **The honesty rule.** Every activity records how it ran.
> `REAL_KAFKA` and `REAL_MONGODB` mean a real Docker service processed the data.
> `SIMULATED` means the programming model was implemented locally and is labelled
> as a simulation. No Hadoop, cloud or Flink cluster deployment is claimed.

**The dashboard is read-only.** It reads the JSON and CSV artefacts written by
completed runs, never recomputes a metric, and never fabricates a number. A
missing result produces an explicit `not_run` state with the command needed to
create it.

### Why it is worth a look

| What it demonstrates | Where to see it |
|---|---|
| Translating authentic HiveQL to executable analytical SQL | [Activity 1](Activity_1_Hive/) · [Hive results](Activity_1_Hive/results/hive_results.json) |
| A real Kafka producer and consumer with windowed aggregation | [Activity 2](Activity_2_Kafka/) · [Kafka results](Activity_2_Kafka/results/stream_results.json) |
| Event-time windows, watermarks and keyed alert state | [Activity 3](Activity_3_Flink/) · [Flink results](Activity_3_Flink/results/flink_results.json) |
| Real MongoDB CRUD, schema validation, indexes and aggregations | [Activity 4](Activity_4_MongoDB/) · [MongoDB results](Activity_4_MongoDB/results/product_catalogue_results.json) |
| Map → shuffle → reduce with measurable intermediate pairs | [Activity 5](Activity_5_Cloud_Analytics/) · [Cloud results](Activity_5_Cloud_Analytics/results/analytics_results.json) |
| Result-file contracts, read-only API design and honest UI states | [Architecture](documentation/architecture.md) · [API reference](documentation/api.md) |
| Reproducible evidence, tests and CI checks | [Evidence](evidence/README.md) · [CI workflow](.github/workflows/ci.yml) |

---

## Five pipelines

| # | Activity | Technology | Mode | Verified result |
|---|---|---|---|---|
| 1 | Supermarket sales analysis | HiveQL translated to embedded DuckDB | `SIMULATED` | 9 queries · 90 rows · 0 failures · 11.942 ms |
| 2 | Real-time traffic monitoring | Apache Kafka 3.9 broker + producer/consumer | `REAL_KAFKA` | 2,000 events · 100 windows · 34 incidents |
| 3 | Patient vitals monitoring | Flink DataStream semantics: `keyBy` → windows → watermarks | `SIMULATED` | 12,000 events · 1,000 windows · 179 alerts · 8 episodes |
| 4 | E-commerce product catalogue | MongoDB 7.0 + PyMongo CRUD and aggregation | `REAL_MONGODB` | 300 inserts · 4 indexes · 4 aggregations |
| 5 | Cloud server-log analytics | Multiprocessing MapReduce (map → shuffle → reduce) | `SIMULATED` | 10,000 logs · 105,735 pairs · 1 suspicious IP |

**Genuinely real:** a single-node Apache Kafka broker and a single-node MongoDB
7.0 server, both started with Docker Compose on the local machine.

**Deliberately simulated:** HiveQL executed on DuckDB instead of a Hadoop/Hive
cluster; Flink's DataStream model emulated in Python instead of a Flink cluster;
MapReduce implemented with local worker processes instead of Hadoop/YARN.

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources["Deterministic data sources"]
        S1["Supermarket CSVs<br/>6,000 orders + 450 customers"]
        S2["Traffic generator<br/>2,000 events"]
        S3["Patient vitals<br/>12,000 readings"]
        S4["Product catalogue<br/>300 products"]
        S5["Web access logs<br/>10,000 lines"]
    end

    subgraph Activities["Five independent activities"]
        A1["HiveQL on DuckDB<br/>SIMULATED"]
        A2["Kafka producer + consumer<br/>REAL_KAFKA"]
        A3["Flink-style windows<br/>SIMULATED"]
        A4["MongoDB CRUD + aggregations<br/>REAL_MONGODB"]
        A5["Multiprocessing MapReduce<br/>SIMULATED"]
    end

    subgraph Services["Local Docker services"]
        K["Apache Kafka 3.9"]
        M["MongoDB 7.0"]
    end

    subgraph Contract["Results-as-files contract"]
        R["Activity_*/results/*.json + *.csv"]
    end

    subgraph Dashboard["Read-only presentation"]
        B["FastAPI result API"]
        F["React 18 + Vite + Recharts"]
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

The five activities never import each other. They communicate with the dashboard
only through self-describing result files. `GET /api/overview` reports both when
the API loaded the files and when the evidence run finished, so "stored" and
"live" are never confused.

Full design notes: [architecture.md](documentation/architecture.md) ·
trade-offs: [technical_decisions.md](documentation/technical_decisions.md).

---

## Dashboard

The redesigned evidence explorer has a responsive sidebar, an API health
indicator, explicit real/simulated badges, accessible loading/error/empty states
and a consistent chart system. The screenshots below are genuine captures of the
running dashboard.

| Overview | Hive sales |
|---|---|
| ![Dashboard overview](screenshots/portfolio/01_overview.webp) | ![Hive sales page](screenshots/portfolio/02_activity1_hive_sales.webp) |
| **Kafka traffic** | **Flink patients** |
| ![Kafka traffic page](screenshots/portfolio/03_activity2_kafka_traffic.webp) | ![Flink patient monitoring page](screenshots/portfolio/04_activity3_flink_patients.webp) |
| **MongoDB catalogue** | **Cloud log analytics** |
| ![MongoDB catalogue page](screenshots/portfolio/05_activity4_mongodb_records.webp) | ![Cloud log analytics page](screenshots/portfolio/06_activity5_cloud_analytics.webp) |

Original submitted terminal and dashboard captures remain in
[`screenshots/`](screenshots/) and are indexed by the
[screenshot manifest](documentation/SCREENSHOT_CAPTURE_MANIFEST.md).

---

## Verified results

Every value is read from the latest successful result JSON and tracked in
[`evidence/execution_status.json`](evidence/execution_status.json). The evidence
run date is **2 December 2026**.

| Activity | Verified result | Run ID |
|---|---|---|
| **1 · Hive** | 6,000 orders + 450 customers · 9 queries · 90 result rows · 0 failures · 11.942 ms total query time | `20261202_123235_32680` |
| **2 · Kafka** | 2,000 produced / 2,000 consumed · 100 windows · 10 segments · 34 incidents · 6,536.6 events/s produce · 322.3 events/s consume | `20261202_122958_32619` |
| **3 · Flink** | 12,000 events · 1,000 closed windows · 179 alerts (117 warning / 62 critical) · 8 episodes · 15.45 ms | `20261202_122014_32320` |
| **4 · MongoDB** | 300 inserted · 301 live after upsert · 4 indexes · 4 aggregation pipelines · MongoDB 7.0.45 · 45.5 ms | `20261202_122014_32320` |
| **5 · Cloud** | 10,000 logs · 105,735 intermediate pairs · 4 mappers · 995 errors (9.95%) · 119 unique IPs · 1 anomaly `203.0.113.66` · 37.08 ms | `20261202_122317_32467` |

The MongoDB live count is **301** because the workload deliberately upserts a
new SKU. That is expected behaviour, not a duplicate.

Detailed results and evidence paths: [results.md](documentation/results.md).
Performance context and interpretation: [performance.md](documentation/performance.md).

---

## Quick start

### Prerequisites

| Tool | Minimum | Notes |
|---|---|---|
| Python | 3.10+ | Tested with Python 3.13 |
| Node.js | 18+ | CI uses Node 20 |
| Docker Desktop | Optional | Required only for the real Kafka and MongoDB runs |
| Git | Recent | Clone and version control |

### Install

```bash
git clone https://github.com/Sanskarmetri/BigData_Systems_Project.git
cd BigData_Systems_Project

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

cd frontend && npm ci && cd ..
```

### Run the activities

```bash
# Real services for Activities 2 and 4
docker compose up -d kafka mongo
docker compose ps

# All five activities, then show evidence status
./run_activity.sh all
./run_activity.sh status
```

Run one activity with `./run_activity.sh 1` … `./run_activity.sh 5`. A failed run
does not create `.done` and does not overwrite earlier successful evidence.

### Start the dashboard

Backend:

```bash
source .venv/bin/activate
API_HOST=127.0.0.1 API_PORT=8000 python -m uvicorn backend.main:app \
  --reload --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **<http://127.0.0.1:5173>**. The API docs are at
**<http://127.0.0.1:8000/docs>**.

Full setup, Docker and configuration details:
[setup_guide.md](documentation/setup_guide.md) ·
command sequence: [DEMO_COMMANDS.md](DEMO_COMMANDS.md) ·
problems: [troubleshooting.md](documentation/troubleshooting.md).

---

## Validation

```bash
# Backend and data contract
python -m pytest tests/ -q                 # 30 passed, 1 expected warning

# Production frontend
cd frontend && npm run build && cd ..

# Compose configuration
docker compose config --quiet

# Repository integrity, links and high-confidence secret scan
python scripts/ci/check_repository.py
python scripts/ci/check_markdown_links.py
python scripts/ci/check_secrets.py
```

The same checks run in [GitHub Actions](.github/workflows/ci.yml) on every push
and pull request: Python tests, frontend install/build, Compose validation and
repository integrity.

The test suite covers pure functions from all five activities, committed result
artefacts, API endpoints, `not_run` handling, chart transforms, mode disclosure
and report consistency.

---

## Documentation

| Document | Contents |
|---|---|
| [Project overview](documentation/project_overview.md) | Objectives, scope, deliverables and success criteria |
| [Architecture](documentation/architecture.md) | Data flow, per-activity models, API, frontend and evidence pipeline |
| [Activity details](documentation/activity_details.md) | Problem, implementation, dataset, commands, results and limitations for all five activities |
| [Results](documentation/results.md) | Verified metrics, run IDs and evidence paths |
| [API reference](documentation/api.md) | Endpoints, response conventions and missing-result behaviour |
| [Setup guide](documentation/setup_guide.md) | Fresh-clone setup on macOS/Linux |
| [Execution guide](documentation/execution_guide.md) | Runner, direct commands, expected output and evidence layout |
| [Deployment guide](documentation/deployment.md) | Vercel + Render preparation and health checks (prepared, not deployed) |
| [Performance notes](documentation/performance.md) | Measured timings, payload sizes and honest interpretation |
| [Troubleshooting](documentation/troubleshooting.md) | Symptom → cause → fix for setup, services, API, CI and reporting |
| [Technical decisions](documentation/technical_decisions.md) | ADR-style trade-offs |
| [Roadmap](documentation/roadmap.md) | Real Hive, Flink, Hadoop MapReduce, multi-broker Kafka and MongoDB replica sets |
| [Project audit](documentation/project_audit.md) | Checklist, exclusions, secret scan and limitations |
| [References](documentation/References.md) | Literature and official documentation |
| [Final report (PDF)](documentation/Big_Data_Systems_Final_Report.pdf) | Complete submitted report |
| [Final report (DOCX)](documentation/Big_Data_Systems_Final_Report.docx) | Editable submitted report |

---

## Deployment status

Configuration for a read-only hosted demo is included:

- `frontend/vercel.json` for the Vite frontend;
- `render.yaml` for the FastAPI backend;
- `backend/Dockerfile` for a container alternative;
- `frontend/.env.example` and updated `CORS_ORIGINS` guidance.

> **No public deployment is claimed.** Deploying requires the owner's Vercel and
> Render accounts and explicit authorization. The repository does not contain
> credentials or invented URLs. Follow [deployment.md](documentation/deployment.md)
> when you are ready to deploy, then verify `/api/health` before publishing a URL.

Hosted infrastructure would serve stored results only; it would not run Kafka,
MongoDB or any activity. See [architecture.md](documentation/architecture.md#11-deployment-topology-prepared-not-executed).

---

## Scope and limitations

- The project runs on one laptop; it is **not** a production or multi-node
  cluster deployment.
- Kafka and MongoDB are single-node Docker services without authentication or
  TLS, suitable only for a local academic demonstration.
- Hive, Flink and MapReduce demonstrate programming models, not the operational
  behaviour of distributed clusters.
- Datasets are synthetic and deterministic, so headline counts are reproducible;
  timings vary by machine.
- The dashboard is read-only. Activities run from the command line.
- No AWS, Azure, GCP, Hadoop or real Flink cluster is used.

**What would make it stronger:** real cluster implementations are documented as
separate, evidence-backed roadmap items — not silently substituted into the
current demo. See [roadmap.md](documentation/roadmap.md).

---

## Roadmap

| Next step | Status |
|---|---|
| Real HiveServer2 execution beside the DuckDB simulation | Not implemented |
| Real Flink DataStream job beside the Python model | Not implemented |
| Hadoop MapReduce on HDFS/YARN beside the local implementation | Not implemented |
| Three-broker Kafka with replication and failover evidence | Not implemented |
| MongoDB replica set with election evidence | Not implemented |
| Public Vercel + Render demo after manual authorization | Prepared, not deployed |

Each item has its own acceptance criteria and definition of done in
[roadmap.md](documentation/roadmap.md).

---

## Repository layout

```text
BigData_Systems_Project/
├── Activity_1_Hive/             HiveQL script, generator, simulator, data, results
├── Activity_2_Kafka/            traffic simulator, producer, consumer, results
├── Activity_3_Flink/            patient simulator, Flink-style processor, results
├── Activity_4_MongoDB/          product catalogue workload, schema, results
├── Activity_5_Cloud_Analytics/  log generator, parser, MapReduce pipeline, results
├── assets/brand/                SVG banner and logo
├── backend/                     FastAPI read-only result API + Dockerfile
├── frontend/                    React 18 + Vite + Recharts dashboard
├── documentation/               Architecture, API, setup, deployment, results, report
├── evidence/                    Selected execution runs, transcripts and status
├── screenshots/                 Genuine submitted captures + portfolio captures
├── scripts/                     Runner, screenshot helper and CI checks
├── tests/                       pytest suite (30 tests)
├── .github/workflows/ci.yml     Tests, frontend build, Compose and integrity checks
├── docker-compose.yml           Kafka + MongoDB (optional engine profiles)
├── render.yaml                  FastAPI deployment blueprint (not deployed)
├── requirements.txt             Shared Python environment
├── run_activity.sh              Authoritative one-command runner
├── DEMO_COMMANDS.md             Copy/paste demonstration sequence
└── README.md
```

The top-level `Activity_*` layout is intentional: the runner, backend, evidence
pipeline and report builder all reference those paths.

---

## License

Released under the [MIT License](LICENSE).

---

<p align="center">
  <strong>Sanskar Metri</strong> · USN 1MS24CI106<br>
  Computer Science and Engineering (AI & ML), Section B<br>
  M. S. Ramaiah Institute of Technology, Bengaluru<br>
  Big Data Systems (CI52) · 2026–2027
</p>
