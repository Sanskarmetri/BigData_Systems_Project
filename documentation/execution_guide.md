# Execution Guide

This guide explains how to run all five activities and where the evidence is
written.

All commands assume you are in the repository root and the virtual environment
is active:

```bash
cd ~/Documents/BigData_Systems_Project
source .venv/bin/activate
```

---

## 1. One-command runner (recommended)

The root `run_activity.sh` is the authoritative runner. It checks
dependencies, starts Kafka/MongoDB when needed, regenerates the dataset, runs
the existing activity program, validates the benchmark, writes evidence and
updates the central status.

```bash
./run_activity.sh 1        # Hive / HiveQL
./run_activity.sh 2        # Kafka (real broker)
./run_activity.sh 3        # Flink-style patient monitoring
./run_activity.sh 4        # MongoDB (real server)
./run_activity.sh 5        # Cloud log analytics
./run_activity.sh all      # 1..5 sequentially, stops on first failure
./run_activity.sh status   # mode + latest status of all five
./run_activity.sh help     # usage and expected benchmarks
```

A successful run exits with code `0` and writes `.done`. A failed run exits
nonzero, writes `.status=1`, does not write `.done`, and leaves earlier
successful evidence untouched.

---

## 2. Expected results

| Activity | Expected result |
|---|---|
| 1 – Hive | 6,000 orders + 450 customers, 9 queries, 90 result rows, 0 failures |
| 2 – Kafka | 2,000 events produced and consumed, 100 windows, 34 incidents, 10 segments |
| 3 – Flink | 12,000 readings, 1,000 windows, 179 alerts, 8 episodes |
| 4 – MongoDB | 300 products inserted, 4 aggregation pipelines, 4 indexes |
| 5 – Cloud | 10,000 log lines, 105,735 intermediate pairs, 1 suspicious IP, 0 failures |

Exact timings and derived values are read from the result JSONs; they can vary
slightly between machines.

---

## 3. Activity 1 — Hive / HiveQL

```bash
.venv/bin/python Activity_1_Hive/src/generate_sales_data.py --orders 6000
.venv/bin/python Activity_1_Hive/src/hive_simulator.py
```

Expected console tail:

```text
queries executed : 9
result rows      : 90
failed           : 0
```

Outputs:

```text
Activity_1_Hive/results/hive_results.json
Activity_1_Hive/results/Q1_*.csv ... Q9_*.csv
Activity_1_Hive/results/revenue_by_channel/000000_0.csv
Activity_1_Hive/results/execution_log.txt
```

Mode: `SIMULATED` — authentic HiveQL translated to SQL and executed in DuckDB.
No Hadoop/Hive cluster is used.

---

## 4. Activity 2 — Kafka

Start the broker first:

```bash
docker compose up -d kafka
docker compose ps
```

Run through the runner (creates a fresh topic automatically):

```bash
./run_activity.sh 2
```

Or run the producer and consumer directly. Use a fresh topic to avoid counting
events from earlier runs:

```bash
TOPIC="traffic_events_run_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python Activity_2_Kafka/producer.py \
  --count 2000 --bootstrap localhost:9092 --topic "$TOPIC"
.venv/bin/python Activity_2_Kafka/consumer.py \
  --bootstrap localhost:9092 --topic "$TOPIC"
```

Expected console summary:

```text
published : 2000 events
consumed  : 2000 events
windows   : 100 x 60s
incidents : 34
MODE      : REAL_KAFKA @ localhost:9092
```

Outputs:

```text
Activity_2_Kafka/results/stream_results.json
Activity_2_Kafka/results/producer_stats.json
Activity_2_Kafka/results/window_aggregates.csv
Activity_2_Kafka/results/segment_stats.csv
Activity_2_Kafka/results/topic_traffic_events.jsonl
```

Mode: `REAL_KAFKA` when the broker and `kafka-python` are available; otherwise
the file-backed fallback records `SIMULATED`.

---

## 5. Activity 3 — Flink-style patient monitoring

```bash
.venv/bin/python Activity_3_Flink/patient_simulator.py --count 12000
.venv/bin/python Activity_3_Flink/flink_processor.py
```

Expected console summary:

```text
windows : 1000 fired
alerts  : 179 across 8 episodes
MODE    : SIMULATED
```

Outputs:

```text
Activity_3_Flink/results/flink_results.json
Activity_3_Flink/results/alerts.json
Activity_3_Flink/results/alerts.csv
Activity_3_Flink/results/window_stats.csv
Activity_3_Flink/results/patient_stream.jsonl
```

Mode: `SIMULATED` — Flink DataStream semantics emulated in-process. No Flink
cluster is used.

---

## 6. Activity 4 — MongoDB product catalogue

Start MongoDB:

```bash
docker compose up -d mongo
docker compose ps
```

Run the primary workload:

```bash
.venv/bin/python Activity_4_MongoDB/product_catalogue.py --count 300
```

Expected console summary:

```text
MODE    : REAL_MONGODB | MongoDB 7.x
CREATE  : inserted=300
UPDATE  : modified=15 via update_many, 1 via update_one
INDEX   : 4 indexes
AGGR    : 4 pipelines
```

Outputs:

```text
Activity_4_MongoDB/results/product_catalogue_results.json
Activity_4_MongoDB/results/product_documents.json
```

Mode: `REAL_MONGODB` when a server is reachable. The submitted run recorded
MongoDB 7.0.45. The `--sim` flag forces the clearly labelled `mongomock`
fallback for testing.

The original patient-record workload is retained as an optional legacy module:

```bash
.venv/bin/python Activity_4_MongoDB/crud.py --records 300
```

---

## 7. Activity 5 — Cloud log analytics

```bash
.venv/bin/python Activity_5_Cloud_Analytics/generate_logs.py --lines 10000
.venv/bin/python Activity_5_Cloud_Analytics/log_processor.py
.venv/bin/python Activity_5_Cloud_Analytics/analytics.py --mappers 4
```

Expected console summary:

```text
MODE      : SIMULATED (MapReduce emulation)
requests  : 10000
pairs     : 105735
anomalies : 1 (203.0.113.66)
```

Outputs:

```text
Activity_5_Cloud_Analytics/results/analytics_results.json
Activity_5_Cloud_Analytics/results/log_parse_summary.json
Activity_5_Cloud_Analytics/results/mapreduce_intermediate_sample.json
Activity_5_Cloud_Analytics/results/top_pages.csv
Activity_5_Cloud_Analytics/results/hourly_traffic.csv
Activity_5_Cloud_Analytics/results/status_distribution.csv
Activity_5_Cloud_Analytics/results/top_ips.csv
```

Mode: `SIMULATED` — local MapReduce model with four Python worker processes.
No Hadoop/YARN/Spark cluster is used.

---

## 8. Tests

```bash
python -m pytest tests/ -v
```

Expected: `30 passed`.

The API tests use FastAPI's test client and do not require the dashboard to be
running.

---

## 9. Dashboard

Backend:

```bash
API_HOST=127.0.0.1 API_PORT=8000 python -m uvicorn backend.main:app \
  --reload --host 127.0.0.1 --port 8000
```

Frontend (second terminal):

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open <http://127.0.0.1:5173>.

Useful API checks:

```bash
curl -s http://127.0.0.1:8000/api/overview
curl -s http://127.0.0.1:8000/api/hive
curl -s http://127.0.0.1:8000/api/kafka
curl -s http://127.0.0.1:8000/api/flink
curl -s http://127.0.0.1:8000/api/mongo/catalogue/summary
curl -s http://127.0.0.1:8000/api/cloud
```

---

## 10. Evidence layout

Each `./run_activity.sh` run creates:

```text
evidence/execution_runs/<run-id>/<Activity>/
├── execution.log          full terminal transcript
├── results.txt            validation table and metrics
├── summary.json           machine-readable checks and paths
├── .status                0 = success, 1 = failure
├── .done                  present only on success
├── previous_results/      results from before this run
└── screenshots/           Terminal captures when available
```

`evidence/latest/<Activity>/` links to the newest run.
`evidence/execution_status.json` contains the central status table shown by
`./run_activity.sh status`.

The GitHub repository includes the **latest successful run for each activity**
and the corresponding transcripts. Older duplicate runs are retained locally
but excluded to keep the repository small.

---

## 11. Rebuilding the final report

```bash
.venv/bin/python documentation/build_final_report.py
.venv/bin/python documentation/build_final_pdf.py
```

Outputs:

```text
documentation/Big_Data_Systems_Final_Report.docx
documentation/Big_Data_Systems_Final_Report.pdf
```

The builder reads the current result JSONs and embeds the genuine screenshots
from `screenshots/`. Regenerate it after re-running activities.
