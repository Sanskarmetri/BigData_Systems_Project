# Project Overview

## Big Data Systems – Practical Implementation of Big Data Technologies

| Field | Detail |
|---|---|
| **Student** | Sanskar Metri |
| **USN** | 1MS24CI106 |
| **Department** | Computer Science and Engineering (Artificial Intelligence and Machine Learning) |
| **Section** | B |
| **College** | M. S. Ramaiah Institute of Technology, Bengaluru |
| **Course** | Big Data Systems (CI52) |
| **Academic year** | 2026–2027 |
| **Platform** | macOS on Apple Silicon |

---

## 1. Introduction

Big data systems combine batch analytics, real-time streaming, stateful stream
processing, document databases and distributed log analysis. This project
implements one practical activity for each of those five paradigms and unifies
their outputs in a single dashboard.

The project is deliberately **honest about execution mode**. Two activities use
real services running in Docker (Apache Kafka and MongoDB). Three activities are
clearly labelled local simulations of HiveQL, Flink DataStream semantics and the
MapReduce programming model. No AWS, Azure, GCP, Hadoop or real Flink cluster is
claimed.

---

## 2. Problem statement

Analyse and demonstrate the core big-data processing models on a single
developer workstation:

1. batch analytical querying over structured files;
2. real-time event ingestion through a message broker;
3. continuous event-time stream processing with state and alerts;
4. flexible document storage with CRUD, indexes and aggregation;
5. large-scale log analysis using the MapReduce model.

Each activity must produce reproducible evidence and be understandable to a
reader who has not seen the code before.

---

## 3. Objectives

1. Write and execute authentic HiveQL queries over retail sales data.
2. Build a producer–topic–consumer pipeline on a real Apache Kafka broker.
3. Implement Flink-style keyed, event-time tumbling windows with watermarks and
   stateful alert detection.
4. Perform a complete MongoDB product-catalogue workload: schema validation,
   CRUD, indexes and four aggregation pipelines.
5. Implement a map → shuffle → reduce pipeline for web-server log analytics.
6. Present all five results through a FastAPI + React dashboard.
7. Preserve genuine execution evidence: logs, result JSONs, CSVs and
   screenshots.
8. Distinguish real service executions from simulations everywhere.

---

## 4. Activities at a glance

| # | Activity | Technology | Mode | Headline result |
|---|---|---|---|---|
| 1 | Supermarket sales analysis | Apache Hive / HiveQL on DuckDB | `SIMULATED` | 9 queries, 90 rows, 0 failures |
| 2 | Real-time traffic monitoring | Apache Kafka + `kafka-python` | `REAL_KAFKA` | 2,000 events, 100 windows, 34 incidents |
| 3 | Patient vitals monitoring | Flink DataStream semantics | `SIMULATED` | 12,000 events, 1,000 windows, 179 alerts, 8 episodes |
| 4 | E-commerce product catalogue | MongoDB + PyMongo | `REAL_MONGODB` | 300 products, 4 aggregations, 4 indexes |
| 5 | Server log analytics | Python multiprocessing MapReduce | `SIMULATED` | 10,000 logs, 105,735 intermediate pairs, 1 suspicious IP |

### What is real?

- **Activity 2:** a real Apache Kafka 3.9 broker ran in Docker on
  `localhost:9092`; broker metadata is stored in the result JSON.
- **Activity 4:** a real MongoDB 7.0.45 server ran on `localhost:27017`; the
  server version is stored in the result JSON.

### What is simulated?

- **Activity 1:** authentic HiveQL executed through a documented HiveQL → SQL
  translation layer in embedded DuckDB. No Hadoop/Hive cluster.
- **Activity 3:** Flink's keyed event-time window, watermark and keyed-state
  semantics emulated in one Python process. No Flink cluster.
- **Activity 5:** the MapReduce model implemented with local Python worker
  processes. No Hadoop/YARN/Spark cluster.

---

## 5. Dashboard

The FastAPI backend reads the activity result files and exposes them as JSON.
The React frontend renders:

- an overview page with a mode badge per activity;
- one detailed page per activity with charts and tables;
- expandable Hive query results;
- Kafka windows, segments and incidents;
- Flink alerts, episodes and patient windows;
- MongoDB CRUD counts, indexes and aggregation results;
- Cloud log KPIs, status distributions and anomaly details.

The dashboard is a **presentation layer only**. It does not recompute any
activity metric.

---

## 6. Deliverables

| Deliverable | Location |
|---|---|
| Source code for five activities | `Activity_1_Hive/` … `Activity_5_Cloud_Analytics/` |
| Backend API | `backend/` |
| Frontend dashboard | `frontend/` |
| Execution runner | `run_activity.sh`, `scripts/execution/` |
| Automated tests | `tests/` |
| Datasets | inside each `Activity_*/data/` directory |
| Selected execution evidence | `evidence/` |
| Screenshots | `screenshots/` |
| Documentation | `documentation/` |
| Final report | `documentation/Big_Data_Systems_Final_Report.pdf` |

---

## 7. Scope and limitations

- The project runs on one laptop; it is not a production cluster deployment.
- Kafka and MongoDB are single-node Docker services with no authentication or
  TLS, suitable only for a local academic demonstration.
- The Hive, Flink and MapReduce activities demonstrate the programming models,
  not the operational behaviour of a distributed cluster.
- Datasets are synthetic but deterministic, so results are reproducible.
- The dashboard is read-only; activities are executed from the command line.

---

## 8. Success criteria

The project is considered successful when:

- all five activities execute and write their result JSONs;
- the automated test suite passes;
- the dashboard loads all five result sets;
- every activity is labelled as real or simulated;
- the final report and README match the latest evidence.
