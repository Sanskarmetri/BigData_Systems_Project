# Results

This document records the verified results of the latest successful evidence run
for each activity. Every number below was read from the JSON artefact named in
the evidence column; nothing is hand-entered or estimated.

> **Evidence snapshot:** 2 December 2026  
> **Central status:** [`evidence/execution_status.json`](../evidence/execution_status.json)  
> **Test suite:** `30 passed, 1 warning`  
> **Docker Compose configuration:** valid  
> **Frontend production build:** succeeded (729 modules, portfolio build)

---

## 1. Summary

| # | Activity | Mode | Headline result | Latest run ID |
|---|---|---|---|---|
| 1 | Hive / HiveQL | `SIMULATED` | 9 queries, 90 result rows, 0 failures | `20261202_123235_32680` |
| 2 | Kafka / Traffic | `REAL_KAFKA` | 2,000 events, 100 windows, 34 incidents | `20261202_122958_32619` |
| 3 | Flink / Patients | `SIMULATED` | 12,000 events, 1,000 windows, 179 alerts, 8 episodes | `20261202_122014_32320` |
| 4 | MongoDB / Catalogue | `REAL_MONGODB` | 300 products, 4 indexes, 4 aggregations | `20261202_122014_32320` |
| 5 | Cloud / Logs | `SIMULATED` | 10,000 logs, 105,735 pairs, 1 anomaly | `20261202_122317_32467` |

All five activities completed with exit code `0` and every validation check
passed (8/8, 10/10, 8/8, 10/10 and 8/8 respectively).

---

## 2. Activity 1 — Apache Hive / HiveQL

**Primary result:** [`Activity_1_Hive/results/hive_results.json`](../Activity_1_Hive/results/hive_results.json)  
**Evidence:** [`evidence/latest/Activity_1_Hive/`](../evidence/latest/Activity_1_Hive/)  
**Run ID:** `20261202_123235_32680`

| Metric | Verified value |
|---|---:|
| Mode | `SIMULATED` |
| Engine | DuckDB 1.1.3 with HiveQL translation |
| Sales fact rows | 6,000 |
| Customer dimension rows | 450 |
| Statements parsed | 16 |
| External tables created | 2 |
| Analytical queries executed | 9 |
| Queries failed | 0 |
| Result rows captured | 90 |
| Total query time | 11.942 ms |
| Slowest query | 4.442 ms |

Query row counts:

| Query | Analysis | Rows |
|---|---|---:|
| Q1 | Total revenue per product category | 6 |
| Q2 | Monthly revenue trend | 12 |
| Q3 | Top 10 products by revenue | 10 |
| Q4 | Revenue by region | 5 |
| Q5 | Average order value per payment method | 5 |
| Q6 | Loyal customers (≥ 8 orders) | 15 |
| Q7 | Revenue by channel (`INSERT OVERWRITE DIRECTORY`) | 4 |
| Q8 | Star-schema join: revenue per customer segment | 3 |
| Q9 | `RANK()` of categories inside each region | 30 |
| **Total** | **9 queries, 0 failures** | **90** |

Per-query CSVs, the Hive-style part file
`results/revenue_by_channel/000000_0.csv`, and the engine log are stored with the
result JSON.

**Interpretation:** the activity demonstrates authentic HiveQL structure —
external tables, a star-schema join, aggregations, a window function and Hive
result export — while explicitly stating that execution used embedded DuckDB,
not a Hadoop/Hive cluster.

---

## 3. Activity 2 — Apache Kafka

**Primary result:** [`Activity_2_Kafka/results/stream_results.json`](../Activity_2_Kafka/results/stream_results.json)  
**Evidence:** [`evidence/latest/Activity_2_Kafka/`](../evidence/latest/Activity_2_Kafka/)  
**Run ID:** `20261202_122958_32619`

| Metric | Verified value |
|---|---:|
| Mode | `REAL_KAFKA` |
| Broker | `localhost:9092` |
| Broker cluster ID | `5L6g3nShT-eMCtK--X86sw` |
| Controller ID | 1 |
| Topic | `traffic_events_run_20261202_122958_32619` |
| Events produced | 2,000 |
| Events consumed | 2,000 |
| Producer throughput | 6,536.6 events/s |
| Consumer throughput | 322.3 events/s |
| Tumbling windows | 100 |
| Road segments | 10 |
| Incidents | 34 |
| Average speed | 56.5 km/h |
| Minimum speed | 4.4 km/h |
| Heavily congested share | 4% |

Broker metadata was captured through
`KafkaAdminClient.describe_cluster()`, so the real-broker claim is backed by
live cluster evidence rather than a label.

**Interpretation:** the consumer throughput is lower than the producer
throughput because the consumer starts, waits for the producer and drains the
topic. The correctness checks that matter are that all 2,000 events were
consumed exactly once in the run and that all 100 windows were formed.

---

## 4. Activity 3 — Apache Flink (DataStream semantics)

**Primary result:** [`Activity_3_Flink/results/flink_results.json`](../Activity_3_Flink/results/flink_results.json)  
**Evidence:** [`evidence/latest/Activity_3_Flink/`](../evidence/latest/Activity_3_Flink/)  
**Run ID:** `20261202_122014_32320`

| Metric | Verified value |
|---|---:|
| Mode | `SIMULATED` |
| Events processed | 12,000 |
| Patients / keyed streams | 10 / 10 |
| Windows fired / pending | 1,000 / 0 |
| Alerts | 179 |
| Warning / critical | 117 / 62 |
| Clinical episodes | 8 |
| Wall time | 15.45 ms |
| Throughput | 776,856.2 events/s |

Alert breakdown:

| Alert type | Count |
|---|---:|
| Tachypnea | 46 |
| Tachycardia | 45 |
| Hypoxia | 31 |
| Hypotension | 31 |
| Bradycardia | 26 |
| **Total** | **179** |

Detected episodes:

| Patient | Type | Severity | Windows | Peak |
|---|---|---|---:|---:|
| P002 | Bradycardia | Critical | 26 | 30.0 bpm |
| P004 | Tachycardia | Warning | 30 | 147.5 bpm |
| P004 | Tachypnea | Warning | 30 | 29.7/min |
| P006 | Tachycardia | Warning | 15 | 149.3 bpm |
| P006 | Tachypnea | Warning | 15 | 28.6/min |
| P007 | Hypoxia | Critical | 31 | 80.1% |
| P008 | Tachypnea | Warning | 1 | 24.8/min |
| P009 | Hypotension | Critical | 31 | 63.3 mmHg |

**Interpretation:** the activity reproduces the essential Flink DataStream
model — keyed streams, event-time tumbling windows, watermark-based firing,
keyed alert state and episode tracking — in one Python process. No Flink
cluster, checkpointing or state backend is used.

---

## 5. Activity 4 — MongoDB

**Primary result:** [`Activity_4_MongoDB/results/product_catalogue_results.json`](../Activity_4_MongoDB/results/product_catalogue_results.json)  
**Evidence:** [`evidence/latest/Activity_4_MongoDB/`](../evidence/latest/Activity_4_MongoDB/)  
**Run ID:** `20261202_122014_32320`

| Metric | Verified value |
|---|---:|
| Mode | `REAL_MONGODB` |
| Server | MongoDB 7.0.45 |
| URI | `mongodb://localhost:27017` |
| Namespace | `ecommerce_db.products` |
| Products inserted | 300 |
| Insert batches | 3 |
| Validation-rejected documents | 0 |
| Live documents after workload | 301 |
| Documents modified via `update_many` | 15 |
| Documents modified via `update_one` | 1 |
| Deleted documents | 0 |
| Aggregation pipelines | 4 |
| Indexes created | 4 |
| Total indexes including `_id_` | 5 |
| Workload time | 45.5 ms |

Indexes:

```text
sku_unique       unique index on sku
category_price   compound index on (category, price)
brand            index on brand
status           index on status
```

Aggregation pipelines:

1. average price and total reviews by category (`$group` + `$sort`);
2. inventory and average rating by brand (`$group` + `$sort`);
3. product count and average price by warehouse (`$group` + `$sort`);
4. product count and average rating by price band (`$bucket`).

**Interpretation:** the live count is 301 because the workload intentionally
upserts a SKU that is not present in the initial 300 documents. MongoDB inserts
one new document. This is expected and is not a duplicate or an error.

---

## 6. Activity 5 — Cloud log analytics (MapReduce)

**Primary result:** [`Activity_5_Cloud_Analytics/results/analytics_results.json`](../Activity_5_Cloud_Analytics/results/analytics_results.json)  
**Evidence:** [`evidence/latest/Activity_5_Cloud_Analytics/`](../evidence/latest/Activity_5_Cloud_Analytics/)  
**Run ID:** `20261202_122317_32467`

| Metric | Verified value |
|---|---:|
| Mode | `SIMULATED` |
| Raw log lines | 10,000 |
| Parsed requests | 10,000 |
| Malformed lines | 0 |
| Mappers / input splits | 4 / 4 |
| Intermediate records | 105,735 |
| Distinct metric families | 14 |
| Map phase | 31.36 ms |
| Shuffle + reduce | 5.68 ms |
| Total wall time | 37.08 ms |
| Throughput | 269,986.3 records/s |
| Unique IPs / URLs | 119 / 20 |
| Data served | 1.508 GB |
| Errors | 995 (9.95%) |
| Bot / API share | 27.50% / 18.65% |

Suspicious client:

| IP | Failed requests | Total requests | Note |
|---|---:|---:|---|
| `203.0.113.66` | 120 | 120 | Possible credential-guessing or scanning; review logs and apply rate limiting |

Top pages:

| Page | Hits |
|---|---:|
| `/static/js/app.bundle.js` | 1,118 |
| `/` | 1,013 |
| `/static/css/main.css` | 965 |
| `/products` | 820 |
| `/search` | 698 |

Error peak: **2026-09-26T03** — 30 errors out of 46 requests.

**Interpretation:** the activity demonstrates the full Map → Shuffle → Reduce
workflow on a realistic synthetic log dataset and shows how batch analytics can
surface operational KPIs and security anomalies. It does not run on
Hadoop/YARN/Spark.

---

## 7. Validation commands and observed output

```bash
# Automated tests
.venv/bin/python -m pytest tests/ -q
# 30 passed, 1 warning in 0.20s

# Docker Compose syntax
docker compose config
# exit code 0

# Frontend production build
cd frontend && npm run build
# ✓ 729 modules transformed
# ✓ built in 765ms
```

The API tests exercise all five routers through FastAPI's test client and do not
require the dashboard to be running.

---

## 8. Evidence integrity notes

- Result JSON files are written by the activity programs themselves; the
  backend and report builder only read them.
- `evidence/execution_status.json` records the latest run ID, mode, metrics,
  checks and exit code for each activity.
- The selected run directories contain the full execution log, `results.txt`,
  `summary.json`, `.status`, `.done` and any captured screenshots.
- Older runs remain on disk for provenance but are excluded from Git to avoid
  publishing hundreds of duplicate artefacts.
- No AWS, Azure, GCP, Hadoop or real Flink cluster result is claimed.
