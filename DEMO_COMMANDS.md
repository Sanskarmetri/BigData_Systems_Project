# Demo Commands

Copy/paste commands for a clean demonstration of all five activities. Run them from the repository root:

```bash
cd /Users/sanskarmetri/Documents/BigData_Systems_Project
```

## 0. One-time environment setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
docker compose -f docker-compose.yml up -d kafka mongo
docker compose -f docker-compose.yml ps
```

Expected services: `bdp-kafka` and `bdp-mongo` are healthy.

Optional alternative for Activity 4: a locally installed MongoDB listening on `127.0.0.1:27017` also works; the result JSON records the version actually used.

## 1. Run all activities (one command each)

The root runner is authoritative. It performs setup checks, starts Kafka/MongoDB
when needed, regenerates data, runs the activity, validates the benchmark,
writes evidence and updates the central status. **No `DEMO_WID` is required.**
Run it from Terminal.app if you also want automatic screenshots.

```bash
./run_activity.sh 1        # Hive / HiveQL
./run_activity.sh 2        # Kafka (real broker)
./run_activity.sh 3        # Flink semantics
./run_activity.sh 4        # MongoDB (real server)
./run_activity.sh 5        # Cloud log analytics
./run_activity.sh all      # 1..5 sequentially, stops on first failure
./run_activity.sh status   # REAL/SIMULATED mode + latest status
./run_activity.sh help     # usage and expected benchmarks
```

All tabular results are printed in full (every column and every row) and the
same complete tables are stored in `results.txt`; there is no "... more rows"
truncation. A failed activity returns nonzero, writes `.status=1`, does **not**
write `.done`, and keeps earlier evidence intact. Successful runs are preserved under
`evidence/execution_runs/<run-id>/<Activity>/` (log, `results.txt`,
`summary.json`, `.status`, `.done`, `previous_results/`, `screenshots/`).
`evidence/latest/<Activity>/` links to the newest run.

## 2. Activity-specific direct commands

These are the exact commands the runner executes, useful for troubleshooting.
Use `.venv/bin/python` (or activate `.venv` first).

### Activity 1 — Hive / Supermarket Sales (SIMULATED HiveQL on DuckDB)

```bash
.venv/bin/python Activity_1_Hive/src/generate_sales_data.py --orders 6000
.venv/bin/python Activity_1_Hive/src/hive_simulator.py
```

Expected: 6,000 orders, 450 customers, 9 queries, 90 result rows, 0 failures.
Output: `Activity_1_Hive/results/hive_results.json` plus per-query CSVs.

### Activity 2 — Kafka / Real-Time Traffic (REAL Kafka)

```bash
# The runner creates a fresh topic per execution to avoid stale events:
TOPIC="traffic_events_run_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python Activity_2_Kafka/producer.py --count 2000 --bootstrap localhost:9092 --topic "$TOPIC"
.venv/bin/python Activity_2_Kafka/consumer.py --bootstrap localhost:9092 --topic "$TOPIC"
```

Expected: 2,000 events produced and consumed, 100 windows, 34 incidents.
Output: `Activity_2_Kafka/results/stream_results.json`, `producer_stats.json`,
`window_aggregates.csv`, `segment_stats.csv`, `topic_traffic_events.jsonl`.
The producer fails honestly if the broker is unavailable.

### Activity 3 — Flink / Patient Monitoring (SIMULATED DataStream semantics)

```bash
.venv/bin/python Activity_3_Flink/patient_simulator.py --count 12000
.venv/bin/python Activity_3_Flink/flink_processor.py
```

Expected: 12,000 records, 1,000 event-time windows, 179 alerts, 8 episodes.
Output: `Activity_3_Flink/results/flink_results.json`, `alerts.json`,
`alerts.csv`, `window_stats.csv`, `patient_stream.jsonl`.

### Activity 4 — MongoDB / E-Commerce Product Catalogue (REAL MongoDB)

```bash
.venv/bin/python Activity_4_MongoDB/product_catalogue.py --count 300
```

Expected: 300 products inserted, 4 aggregation pipelines, 4 indexes.
Output: `Activity_4_MongoDB/results/product_catalogue_results.json` and
`product_documents.json`. The workload requires a live MongoDB on
`localhost:27017`; it fails rather than silently simulating.

### Activity 5 — Cloud Log Analytics (SIMULATED MapReduce with multiprocessing)

```bash
.venv/bin/python Activity_5_Cloud_Analytics/generate_logs.py --lines 10000
.venv/bin/python Activity_5_Cloud_Analytics/log_processor.py
.venv/bin/python Activity_5_Cloud_Analytics/analytics.py --mappers 4
```

Expected: 10,000 log lines, 105,735 intermediate pairs, 1 anomaly.
Output: `Activity_5_Cloud_Analytics/results/analytics_results.json`,
`log_parse_summary.json`, `mapreduce_intermediate_sample.json`, and CSV reports.

## 3. Tests

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

## 4. Dashboard

```bash
source .venv/bin/activate
API_HOST=127.0.0.1 API_PORT=8000 python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open <http://127.0.0.1:5173>.

Quick API smoke checks:

```bash
curl -s http://127.0.0.1:8000/api/overview
curl -s http://127.0.0.1:8000/api/hive
curl -s http://127.0.0.1:8000/api/kafka
curl -s http://127.0.0.1:8000/api/flink
curl -s http://127.0.0.1:8000/api/mongo/catalogue/summary
curl -s http://127.0.0.1:8000/api/cloud
```

Rebuild production frontend assets:

```bash
cd frontend && npm run build
```

## 5. Screenshots and final report

`./run_activity.sh` attempts automatic per-step screenshots when launched from
Terminal.app (`evidence/execution_runs/<run-id>/<Activity>/screenshots/`). If
Screen Recording permission is unavailable it says so and skips them. The six
images embedded by the report builder are already present in `screenshots/`:

```text
screenshots/01_Hive.png
screenshots/02_Kafka.png
screenshots/03_Flink.png
screenshots/04_MongoDB.png
screenshots/05_Cloud_Analytics.png
screenshots/06_Dashboard.png
```

The dashboard preview images used by the README are a separate set
(`screenshots/01_overview.png` … `screenshots/06_activity5_cloud_analytics.png`).
If you replace any capture, follow `documentation/MANUAL_SCREENSHOT_GUIDE.md`.

Rebuild the report so the images and current JSON values are embedded:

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
