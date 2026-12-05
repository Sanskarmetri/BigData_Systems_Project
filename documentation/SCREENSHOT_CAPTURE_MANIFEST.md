# Screenshot capture manifest — BDS Self-study Components Report

Target: **34 numbered activity figures** in the same distribution as the
reference report:

| Activity | Figures | Count |
|---|---|---|
| 1 — Hive | 1.1–1.8 | 8 |
| 2 — Kafka | 2.1–2.11 | 11 |
| 3 — Flink | 3.1–3.2 | 2 |
| 4 — MongoDB | 4.1–4.7 | 7 |
| 5 — Cloud analytics | 5.1–5.6 | 6 |

Status key: **KEEP** = genuine image already matches the current result JSON;
**RECAPTURE** = genuine image exists but shows older numbers; **NEW** = not yet
captured. All captures must come from this project on this Mac. Do not reuse
any image from the friend's report.

> Automated `screencapture` is blocked here (see `MANUAL_SCREENSHOT_GUIDE.md`).
> Use ⌘⇧4 then Space and click the Terminal/browser window, or run
> `bash scripts/capture_terminal.sh <n>` to open a titled Terminal window.
>
> The redesigned README uses a separate, script-generated set of dashboard
> captures in [`screenshots/portfolio/`](../screenshots/portfolio/README.md).
> Those WebP images are portfolio assets; this manifest continues to track the
> numbered report figures below.

---

## Activity 1 — Hive (8)

| Fig | Status | File / what must be visible | How to reproduce |
|---|---|---|---|
| 1.1 | NEW | `screenshots/A1_01_dataset.png` — CSV headers and row counts for both tables | `head -3 Activity_1_Hive/data/sales_data.csv; head -3 Activity_1_Hive/data/customers_dim.csv; wc -l Activity_1_Hive/data/*.csv` |
| 1.2 | NEW | `screenshots/A1_02_hql_ddl.png` — external tables + Q1–Q3 | `sed -n '1,80p' Activity_1_Hive/queries/sales_analysis.hql` |
| 1.3 | NEW | `screenshots/A1_03_hql_queries.png` — Q7 `INSERT OVERWRITE DIRECTORY`, Q8 join, Q9 window | `sed -n '81,200p' Activity_1_Hive/queries/sales_analysis.hql` |
| 1.4 | KEEP | `screenshots/01_Hive.png` — mode SIMULATED, table load, Q1–Q9, `queries executed : 9` | already captured |
| 1.5 | NEW | `screenshots/A1_05_query_tail.png` — Q7–Q9 plus `result rows : 90`, `failed : 0` | `bash scripts/run_activity.sh 1`, resize Terminal so the tail is visible |
| 1.6 | NEW | `screenshots/A1_06_q8_join.png` — star-schema segment revenue rows | `column -s, -t Activity_1_Hive/results/Q8_star_schema_join_revenue_per_customer_segment.csv | head -12` |
| 1.7 | NEW | `screenshots/A1_07_q9_window.png` — region ranks and Hive part file | `column -s, -t Activity_1_Hive/results/Q9_window_function_rank_categories_inside_every_region.csv | head -12; cat Activity_1_Hive/results/revenue_by_channel/000000_0.csv` |
| 1.8 | RECAPTURE | `screenshots/02_activity1_hive_sales.png` — `/hive` page, SIMULATED badge, 9 queries / 90 rows / 12.6 ms | start API + Vite, open `http://localhost:5173/hive`, then `node scripts/screenshot_dashboard.mjs` |

## Activity 2 — Kafka (11)

| Fig | Status | File / what must be visible | How to reproduce |
|---|---|---|---|
| 2.1 | NEW | `screenshots/A2_01_services.png` — `bdp-kafka` running | `docker compose ps` |
| 2.2 | NEW | `screenshots/A2_02_broker_metadata.png` — cluster/controller IDs, brokers, `source` | `.venv/bin/python -c "import json;d=json.load(open('Activity_2_Kafka/results/stream_results.json'));print(json.dumps(d['broker_evidence'],indent=2))"` |
| 2.3 | NEW | `screenshots/A2_03_event_sample.png` — three JSONL events | `head -3 Activity_2_Kafka/results/topic_traffic_events.jsonl` |
| 2.4 | NEW | `screenshots/A2_04_generator.png` — deterministic event generation | `.venv/bin/python Activity_2_Kafka/traffic_simulator.py --count 5` |
| 2.5 | KEEP | `screenshots/02_Kafka.png` — producer `published : 2000 events`, REAL_KAFKA @ localhost:9092 | already captured |
| 2.6 | NEW | `screenshots/A2_06_consumer.png` — consumer-only window: `consumed : 2000 events`, `100 x 60s`, 34 incidents | `cd Activity_2_Kafka && ../.venv/bin/python consumer.py` in its own Terminal |
| 2.7 | NEW | `screenshots/A2_07_windows.png` — 60 s window aggregates | `column -s, -t Activity_2_Kafka/results/window_aggregates.csv | head -12` |
| 2.8 | NEW | `screenshots/A2_08_segments.png` — 10 road-segment statistics | `column -s, -t Activity_2_Kafka/results/segment_stats.csv` |
| 2.9 | NEW | `screenshots/A2_09_incidents.png` — incident records | `.venv/bin/python -c "import json;d=json.load(open('Activity_2_Kafka/results/stream_results.json'));print(json.dumps(d['incidents'][:5],indent=2))"` |
| 2.10 | RECAPTURE | `screenshots/03_activity2_kafka_traffic.png` — `/kafka` page, REAL_KAFKA badge, 2 000 events, 100 windows | dashboard recapture |
| 2.11 | NEW | `screenshots/A2_11_api.png` — API summary response | `curl -s http://127.0.0.1:8000/api/kafka/summary | .venv/bin/python -m json.tool | head -40` |

## Activity 3 — Flink (2)

| Fig | Status | File / what must be visible | How to reproduce |
|---|---|---|---|
| 3.1 | KEEP | `screenshots/03_Flink.png` — SIMULATED, 12 000 events, 1 000 windows, 179 alerts, 8 episodes | already captured |
| 3.2 | RECAPTURE | `screenshots/04_activity3_flink_patients.png` — `/flink` page with current 12 000 / 1 000 / 179 / 8 and current throughput | dashboard recapture |

## Activity 4 — MongoDB (7)

| Fig | Status | File / what must be visible | How to reproduce |
|---|---|---|---|
| 4.1 | NEW | `screenshots/A4_01_schema.png` — product schema / validation | `sed -n '1,90p' Activity_4_MongoDB/models/product.py` |
| 4.2 | NEW | `screenshots/A4_02_server.png` — REAL_MONGODB, engine 7.0.45, URI, db/collection | `.venv/bin/python -c "import json;d=json.load(open('Activity_4_MongoDB/results/product_catalogue_results.json'));print(d['mode']);print(d['engine']);print(d['uri']);print(d['database'],d['collection'])"` |
| 4.3 | KEEP | `screenshots/04_MongoDB.png` — insert 300, update 15 via update_many + 1 via update_one, delete 0, 4 indexes, 4 pipelines | already captured |
| 4.4 | NEW | `screenshots/A4_04_crud.png` — operation counts | `.venv/bin/python -c "import json;d=json.load(open('Activity_4_MongoDB/results/product_catalogue_results.json'));print(json.dumps(d['operations'],indent=2))"` |
| 4.5 | NEW | `screenshots/A4_05_indexes.png` — four index names | `.venv/bin/python -c "import json;d=json.load(open('Activity_4_MongoDB/results/product_catalogue_results.json'));print(json.dumps(d['operations']['indexes'],indent=2))"` |
| 4.6 | NEW | `screenshots/A4_06_aggregations.png` — four pipeline results | `.venv/bin/python -c "import json;d=json.load(open('Activity_4_MongoDB/results/product_catalogue_results.json'));print(json.dumps(d['aggregations'],indent=2)[:3000])"` |
| 4.7 | RECAPTURE | `screenshots/05_activity4_mongodb_records.png` — `/mongo` page showing **300 inserted / 16 modified / 0 deleted** (old capture wrongly shows 31/10) | dashboard recapture |

## Activity 5 — Cloud analytics (6)

| Fig | Status | File / what must be visible | How to reproduce |
|---|---|---|---|
| 5.1 | NEW | `screenshots/A5_01_logs.png` — raw Combined log lines and parsed CSV header | `head -3 Activity_5_Cloud_Analytics/data/web_access_logs.log; head -3 Activity_5_Cloud_Analytics/data/parsed_logs.csv` |
| 5.2 | NEW | `screenshots/A5_02_parse.png` — 10 000 read / parsed / 0 malformed | `cat Activity_5_Cloud_Analytics/results/log_parse_summary.json` |
| 5.3 | NEW | `screenshots/A5_03_map_pairs.png` — intermediate map key/value pairs | `head -c 1500 Activity_5_Cloud_Analytics/results/mapreduce_intermediate_sample.json` |
| 5.4 | KEEP | `screenshots/05_Cloud_Analytics.png` — SIMULATED, 4 workers, 105 735 pairs, KPIs, 1 anomaly | already captured |
| 5.5 | NEW | `screenshots/A5_05_anomaly.png` — suspicious IP 203.0.113.66 and error peak | `.venv/bin/python -c "import json;d=json.load(open('Activity_5_Cloud_Analytics/results/analytics_results.json'));print(json.dumps(d['anomalies'],indent=2));print(json.dumps(d['error_peak'],indent=2))"` |
| 5.6 | RECAPTURE | `screenshots/06_activity5_cloud_analytics.png` — `/analytics` page showing **68.99 ms** (old capture shows 39.79 ms) | dashboard recapture |

## Non-numbered frontispiece

Recapture `screenshots/01_overview.png` so the overview shows the current
headlines (300 / 16 / 0 for MongoDB, 68.99 ms for cloud, 2 real + 3 simulated).

## Dashboard recapture procedure

```bash
cd ~/Documents/BigData_Systems_Project
# terminal 1
.venv/bin/python -m uvicorn backend.main:app --port 8000
# terminal 2
cd frontend && npm run dev -- --host 127.0.0.1 --port 5173
# terminal 3
node scripts/screenshot_dashboard.mjs http://localhost:5173
```

This overwrites only the six dashboard PNGs in `screenshots/`; no result JSON
or implementation file is touched.
