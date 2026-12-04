# Activity Details

Detailed explanation of all five activities. Every result below was read from
the activity result JSON produced by the run recorded in
`evidence/execution_status.json` (2 December 2026).

> **Accuracy note:** Activities 1, 3 and 5 are **simulated** implementations of
> their processing models. Activities 2 and 4 used real Docker services. The
> distinction is repeated in every result file and in the dashboard badge.

---

# Activity 1 — Hive: Big Data Analysis using HiveQL

## What is Hive?

Apache Hive is a data-warehouse layer for Hadoop. It stores structured files in
HDFS (or another compatible filesystem) and exposes them through HiveQL, a
SQL-like language that is translated into distributed jobs.

## Why is it used?

Hive lets analysts work with petabytes of warehouse data using familiar SQL
concepts: external tables, partitions, joins, aggregations and window
functions. It separates the table definition from the underlying files.

## Problem being solved

A supermarket wants to analyse one year of sales:

- revenue per product category;
- monthly revenue trend;
- top products;
- revenue per region and channel;
- average order value per payment method;
- loyal customers;
- revenue by customer segment using a star-schema join;
- category ranking inside each region.

## Architecture

```mermaid
flowchart LR
    HQL["sales_analysis.hql<br/>authentic HiveQL"] --> SIM["hive_simulator.py"]
    SIM --> SPLIT["Quote-aware<br/>statement splitter"]
    SPLIT --> MAP["LOCATION → local CSV<br/>external-table mapping"]
    MAP --> TRANSLATE["HiveQL → ANSI SQL<br/>NVL, CAST, db qualifiers"]
    TRANSLATE --> DUCK["Embedded DuckDB"]
    DUCK --> OUT["9 result sets<br/>90 rows + per-query CSVs"]
```

## How the implementation works

`Activity_1_Hive/src/hive_simulator.py`:

1. splits the `.hql` script into 16 statements;
2. skips cluster-only `SET`, `CREATE DATABASE` and `USE` statements;
3. maps each `CREATE EXTERNAL TABLE ... LOCATION` to the matching CSV;
4. translates Hive-specific syntax to portable SQL;
5. executes the 9 analytical queries in DuckDB;
6. writes `hive_results.json`, one CSV per query, the Q7 part file and an
   execution log.

The HiveQL file itself is unchanged HiveQL. The same file is intended to run on
a HiveServer2 endpoint with `--real` and `pyhive`, but the submitted run uses
the local DuckDB path.

## Dataset

| File | Rows | Description |
|---|---:|---|
| `Activity_1_Hive/data/sales_data.csv` | 6,000 | Fact table: orders, dates, customer, region, category, product, units, price, amount, payment method, channel |
| `Activity_1_Hive/data/customers_dim.csv` | 450 | Dimension table: customer name, region, segment, signup date |

The generator is deterministic (seed 42), so rerunning produces the same data.

## Execution

```bash
.venv/bin/python Activity_1_Hive/src/generate_sales_data.py --orders 6000
.venv/bin/python Activity_1_Hive/src/hive_simulator.py
```

## Query results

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

Measured query time: **11.942 ms** total; slowest query **4.442 ms**.

## Screenshots

![Hive dataset](../screenshots/A1_01_dataset.png)
![Hive DDL](../screenshots/A1_02_hql_ddl.png)
![Hive query results](../screenshots/A1_06_q8_join.png)
![Hive dashboard page](../screenshots/02_activity1_hive_sales.png)

## Limitations

- No Hadoop/Hive cluster is deployed.
- The HiveQL → SQL translation layer supports the constructs used in this
  activity, not every Hive feature.
- The data is synthetic.

## Conclusion

The activity demonstrates the structure of a Hive warehouse workload —
external tables, star-schema joins, aggregations, window functions and Hive
result export — while being explicit that execution happened on an embedded
engine rather than a cluster.

---

# Activity 2 — Apache Kafka: Real-Time Data Streaming

## What is Kafka?

Apache Kafka is a distributed event-streaming platform. Producers publish
records to topics; consumers read them independently. Topics can be partitioned
and replicated, and records are retained for a configurable period.

## Why is it used?

Kafka decouples data producers from consumers, absorbs bursts, supports
multiple independent consumers and enables real-time pipelines without
tightly coupling systems.

## Problem being solved

Monitor vehicle telemetry from 10 road segments in real time:

- publish 2,000 traffic events;
- consume them through a separate process;
- build 60-second tumbling windows;
- compute average/minimum speed and congestion;
- detect sharp speed drops as incidents;
- produce per-segment statistics.

## Architecture

```mermaid
sequenceDiagram
    participant Sim as traffic_simulator.py
    participant Prod as producer.py
    participant K as Kafka topic
    participant Cons as consumer.py
    participant Out as results

    Sim->>Prod: 2,000 ordered events
    Prod->>K: publish JSON records
    K-->>Cons: consume records
    Cons->>Cons: 60-second tumbling windows
    Cons->>Cons: segment stats + incident detection
    Cons->>Out: stream_results.json + CSVs
```

## How the implementation works

- `traffic_simulator.py` generates deterministic events for 10 road segments
  with speed, weather and incident metadata.
- `producer.py` publishes to a Kafka topic using `kafka-python` and records
  broker metadata through `KafkaAdminClient.describe_cluster()`.
- `consumer.py` reads the topic, groups events into 60-second windows, computes
  per-window and per-segment statistics, and detects incidents.
- The runner creates a fresh topic per execution so old events cannot inflate
  the counts.
- A JSONL file-broker fallback exists for machines without Docker and is
  labelled `SIMULATED`.

## Dataset

- 2,000 synthetic traffic events.
- 10 road segments.
- Event timestamps covering 2026-10-01 from 08:00 UTC.
- 60-second tumbling windows.

## Execution

```bash
docker compose up -d kafka
./run_activity.sh 2
```

Or directly:

```bash
TOPIC="traffic_events_run_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python Activity_2_Kafka/producer.py \
  --count 2000 --bootstrap localhost:9092 --topic "$TOPIC"
.venv/bin/python Activity_2_Kafka/consumer.py \
  --bootstrap localhost:9092 --topic "$TOPIC"
```

## Results

| Metric | Value |
|---|---:|
| Mode | `REAL_KAFKA` |
| Broker | `localhost:9092` |
| Broker cluster ID | `5L6g3nShT-eMCtK--X86sw` |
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

The consumer throughput is lower than the producer throughput because the
consumer starts, waits for the producer, and drains the topic; the important
correctness checks are that **all 2,000 events were consumed exactly once in
the run** and that all 100 windows were formed.

Slowest segments in this run: `B2-Inbound` (36.7 km/h), `B2-Outbound`
(38.0 km/h), `R7-North` (44.4 km/h).

## Screenshots

![Kafka services](../screenshots/A2_01_services.png)
![Kafka broker metadata](../screenshots/A2_02_broker_metadata.png)
![Kafka consumer windows](../screenshots/A2_07_windows.png)
![Kafka dashboard page](../screenshots/03_activity2_kafka_traffic.png)

## Limitations

- Single-broker Docker deployment, not a production cluster.
- No replication, schema registry, Kafka Streams or ksqlDB.
- Synthetic events.
- Local broker only; no cloud-managed Kafka service is used.

## Conclusion

The activity demonstrates a genuine producer–broker–consumer pipeline with
windowed stream aggregation and real broker evidence.

---

# Activity 3 — Apache Flink: Real-Time Patient Monitoring and Alert Detection

## What is Flink?

Apache Flink is a distributed stream-processing engine. It supports event-time
processing, watermarks, keyed state, windows, checkpointing and exactly-once
semantics.

## Why is it used?

Flink is designed for continuous low-latency computation over unbounded streams.
In healthcare monitoring, it can evaluate vital signs as they arrive and raise
alerts without waiting for a batch job.

## Problem being solved

Monitor 10 patients continuously:

- process 12,000 vital-sign readings;
- key the stream by patient;
- use 60-second event-time tumbling windows;
- fire windows when a watermark passes the window end;
- apply clinical alert rules on each closed window;
- merge consecutive alerts into clinical episodes.

## Architecture

```mermaid
flowchart LR
    P["patient_simulator.py<br/>12,000 readings"] --> KEY["keyBy(patient_id)"]
    KEY --> WIN["60s event-time<br/>tumbling window"]
    WIN --> WM["Watermark =<br/>max event time seen"]
    WM --> ALERT["Keyed alert function<br/>tachycardia, bradycardia,<br/>hypoxia, hypotension,<br/>hyperthermia, tachypnea"]
    ALERT --> EP["Episode merge<br/>consecutive alerts"]
    EP --> R["flink_results.json<br/>alerts.json / alerts.csv"]
```

## Alert rules

| Type | Metric | Condition | Critical when |
|---|---|---|---|
| Tachycardia | average heart rate | > 120 bpm | ≥ 150 |
| Bradycardia | minimum heart rate | < 50 bpm | ≤ 40 |
| Hypoxia | minimum SpO₂ | < 90% | ≤ 85% |
| Hypotension | minimum systolic BP | < 90 mmHg | ≤ 70 |
| Hyperthermia | maximum temperature | ≥ 39.0 °C | ≥ 40.0 |
| Tachypnea | maximum respiration rate | ≥ 24/min | ≥ 35 |

## Dataset

- 10 patients (`P001`–`P010`).
- 12,000 simulated readings, 5 seconds apart.
- 1,000 closed 60-second windows (12 readings per patient per window).
- Scripted deterioration episodes for selected patients.

## Execution

```bash
.venv/bin/python Activity_3_Flink/patient_simulator.py --count 12000
.venv/bin/python Activity_3_Flink/flink_processor.py
```

## Results

| Metric | Value |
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

Alert breakdown: tachypnea 46, tachycardia 45, hypoxia 31, hypotension 31,
bradycardia 26.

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

## Screenshots

![Flink execution](../screenshots/03_Flink.png)
![Flink dashboard page](../screenshots/04_activity3_flink_patients.png)

## Limitations

- No Flink cluster, checkpointing, state backend or savepoint is used.
- Semantics are emulated in one Python process.
- The data is synthetic and the rules are simplified.
- The disabled `--real` PyFlink path is not part of the submitted run.

## Conclusion

The activity reproduces the essential Flink DataStream programming model —
keyed streams, event-time windows, watermarks, stateful alert evaluation and
episode tracking — while clearly labelling the execution as a simulation.

---

# Activity 4 — MongoDB: NoSQL Database and Product Catalogue

## What is MongoDB?

MongoDB is a document-oriented NoSQL database. Documents are stored in
BSON/JSON-like form inside collections, with flexible schemas, secondary
indexes and a powerful aggregation pipeline.

## Why is it used?

Product catalogues have variable attributes across categories. A document
store lets each product carry its own shape without a rigid relational schema,
while still supporting validation, indexes and analytics.

## Problem being solved

Build an e-commerce catalogue that supports:

- validated insertion of 300 products;
- filtered reads, projections, sorting and limits;
- updates, an upsert and deletes;
- four indexes for common access patterns;
- four aggregation pipelines for category, brand, warehouse and price-band
  analysis.

## Architecture

```mermaid
flowchart TD
    GEN["models/product.py<br/>300 deterministic products"] --> VAL["JSON-schema validation"]
    VAL --> INS["Insert in batches of 100"]
    INS --> CRUD["Read / update / upsert / delete"]
    CRUD --> IDX["4 indexes"]
    IDX --> AGG["4 aggregation pipelines"]
    AGG --> OUT["product_catalogue_results.json"]
```

## Dataset

`Activity_4_MongoDB/models/product.py` deterministically generates 300 product
documents. Each document contains:

- SKU (`SKU-0001` …), name, brand, category;
- price, stock, rating, review count;
- tags, warehouse, status, added-on timestamp.

## Execution

```bash
docker compose up -d mongo
.venv/bin/python Activity_4_MongoDB/product_catalogue.py --count 300
```

## Results

| Metric | Value |
|---|---:|
| Mode | `REAL_MONGODB` |
| Server | MongoDB 7.0.45 |
| URI | `mongodb://localhost:27017` |
| Namespace | `ecommerce_db.products` |
| Products inserted | 300 |
| Live documents after workload | 301 |
| Documents modified via `update_many` | 15 |
| Documents modified via `update_one` | 1 |
| Deleted | 0 |
| Aggregation pipelines | 4 |
| Indexes created | 4 |
| Total indexes including `_id_` | 5 |
| Workload time | 45.5 ms |

The live count is **301** because the workload intentionally performs an upsert
for a SKU that is not present in the initial 300 documents; MongoDB inserts one
new document. This is expected behaviour, not a duplicate or an error.

Indexes created:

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

## Screenshots

![MongoDB schema](../screenshots/A4_01_schema.png)
![MongoDB server](../screenshots/A4_02_server.png)
![MongoDB CRUD](../screenshots/A4_04_crud.png)
![MongoDB indexes](../screenshots/A4_05_indexes.png)
![MongoDB dashboard page](../screenshots/05_activity4_mongodb_records.png)

## Limitations

- Single-node local MongoDB with no authentication or TLS.
- Synthetic catalogue data.
- No sharding, replica set or transactions across collections.
- The original patient-record workload is retained only as a clearly labelled
  legacy module.

## Conclusion

The activity demonstrates a complete document-database workload: schema
validation, CRUD, indexes and aggregation against a real MongoDB server.

---

# Activity 5 — Cloud Analytics: Server Log Analysis using MapReduce

## What is MapReduce?

MapReduce is a programming model for processing large datasets in parallel:

1. **Map** — transform each input record into intermediate key/value pairs.
2. **Shuffle** — group pairs by key.
3. **Reduce** — aggregate the values for each key.

## Why is it used?

MapReduce scales batch analytics across many machines and is the conceptual
basis for Hadoop, Spark and many cloud data-processing services.

## Problem being solved

Analyse one week of web-server access logs:

- parse 10,000 Apache Combined Log Format lines;
- compute request, byte and error KPIs;
- build status, hourly, page, IP and user-agent distributions;
- detect suspicious client behaviour;
- expose the MapReduce phases and intermediate record count.

## Architecture

```mermaid
flowchart LR
    RAW["10,000 raw log lines"] --> PARSE["log_processor.py<br/>parse + normalise"]
    PARSE --> CSV["parsed_logs.csv"]
    CSV --> SPLIT["4 input splits"]
    SPLIT --> M["4 map workers<br/>multiprocessing"]
    M --> SH["Shuffle<br/>group by key"]
    SH --> RED["Reduce<br/>counters / sums / bytes"]
    RED --> OUT["analytics_results.json<br/>CSV reports"]
```

## Dataset

- 10,000 lines in Apache Combined Log Format.
- Seven days: 2026-09-24 to 2026-09-30.
- Diurnal traffic pattern.
- Static assets, JSON API traffic and crawlers.
- A deployment-window 5xx burst.
- One credential-guessing burst from `203.0.113.66`.

## Execution

```bash
.venv/bin/python Activity_5_Cloud_Analytics/generate_logs.py --lines 10000
.venv/bin/python Activity_5_Cloud_Analytics/log_processor.py
.venv/bin/python Activity_5_Cloud_Analytics/analytics.py --mappers 4
```

## Results

| Metric | Value |
|---|---:|
| Mode | `SIMULATED` |
| Raw log lines | 10,000 |
| Parsed requests | 10,000 |
| Malformed lines | 0 |
| Mappers / input splits | 4 / 4 |
| Intermediate records | 105,735 |
| Distinct keys | 14 metric families |
| Map phase | 31.36 ms |
| Shuffle + reduce | 5.68 ms |
| Total wall time | 37.08 ms |
| Throughput | 269,986.3 records/s |
| Unique IPs / URLs | 119 / 20 |
| Data served | 1.508 GB |
| Errors | 995 (9.95%) |
| Bot / API share | 27.50% / 18.65% |

Suspicious IP:

| IP | Failed requests | Total requests | Note |
|---|---:|---:|---|
| `203.0.113.66` | 120 | 120 | Possible credential-guessing or scanning; review logs and apply rate limiting |

Top pages: `/static/js/app.bundle.js` (1,118 hits), `/` (1,013),
`/static/css/main.css` (965), `/products` (820), `/search` (698).

Error peak: **2026-09-26T03** — 30 errors out of 46 requests.

## Screenshots

![Cloud logs](../screenshots/A5_01_logs.png)
![Cloud parsing](../screenshots/A5_02_parse.png)
![Cloud MapReduce pairs](../screenshots/A5_03_map_pairs.png)
![Cloud anomaly](../screenshots/A5_05_anomaly.png)
![Cloud dashboard page](../screenshots/06_activity5_cloud_analytics.png)

## Limitations

- No Hadoop, YARN or Spark cluster is deployed.
- The MapReduce model is implemented with local Python processes.
- The logs are synthetic; the suspicious IP is part of the generated dataset.
- The disabled `--spark` path is not part of the submitted run.

## Conclusion

The activity demonstrates the full Map → Shuffle → Reduce workflow on a
realistic log dataset and shows how batch analytics can surface operational
KPIs and security anomalies.
