# Performance Notes

This document records the performance characteristics of the submitted run and
the dashboard. It is **not** a production benchmark. All timings were observed
on the local development machine and are reported with the workload context that
produced them.

---

## 1. What the numbers mean

| Activity | Workload | Reported processing time |
|---|---|---:|
| Hive / HiveQL | 6,000 orders + 450 customers, 9 queries | 11.942 ms total query time |
| Kafka | 2,000 events, 100 tumbling windows | 306 ms produce · 6,206 ms consume |
| Flink semantics | 12,000 readings, 1,000 closed windows | 15.45 ms |
| MongoDB | 300 inserts + CRUD + 4 aggregations | 45.5 ms |
| MapReduce | 10,000 log lines, 4 map workers | 37.08 ms |

The activity JSON files are the source of truth. The values above are copied
from the result documents, not from this Markdown file.

### Hive

- Nine analytical statements completed with zero failures.
- Query time is the sum of the embedded DuckDB statements.
- The run is a **simulation of HiveQL execution**, so the timing excludes
  HiveServer2, Tez, YARN and HDFS overhead by design.

### Kafka

- A real `apache/kafka:3.9.0` broker accepted 2,000 JSON messages.
- Producer throughput was **6,536.6 events/s**; consumer throughput was
  **322.3 events/s**.
- The consumer also performs 60-second tumbling-window aggregation, per-segment
  statistics and incident detection. That explains most of the gap between
  produce and consume rates.
- The reported numbers are for a single broker, a single producer and a single
  consumer on one machine. They should not be used as a capacity estimate.

### Flink semantics

- 12,000 readings were processed in 15.45 ms by an in-process Python model.
- The model intentionally reproduces event-time windows, watermarks and keyed
  alert state. It does not pay for network shuffles, checkpointing or a
  distributed state backend.

### MongoDB

- 300 products were inserted in batches, followed by CRUD and four aggregation
  pipelines.
- The run used a real MongoDB 7.0.45 server in Docker.
- The 45.5 ms figure is the workload's measured timing, not a database
  benchmark. Index creation and container startup are outside that window.

### MapReduce

- 10,000 parsed requests produced **105,735 intermediate key/value pairs**.
- Four mapper processes were used, followed by a single in-process shuffle and
  reduce stage.
- 995 requests (9.95%) were errors; one suspicious IP was identified.
- This is the MapReduce programming model on local processes, not
  Hadoop/YARN/Spark.

---

## 2. Dashboard API performance

Measured locally with the built frontend served by FastAPI:

| Endpoint | HTTP | Response size | Observed time |
|---|---:|---:|---:|
| `/api/overview` | 200 | 2.0 KB | 4.3 ms |
| `/api/hive` | 200 | 13.1 KB | 1.2 ms |
| `/api/kafka` | 200 | 24.0 KB | 1.2 ms |
| `/api/flink` | 200 | 313 KB | 5.2 ms |
| `/api/mongo/catalogue` | 200 | 4.1 KB | 0.7 ms |
| `/api/analytics` | 200 | 15.5 KB | 0.9 ms |

These measurements are warm-cache, localhost, single-request observations. They
are useful for spotting an unexpectedly large payload; they are not a load test.

### Payload note

`/api/flink` is the largest activity document because it contains the complete
closed-window and alert detail. The dashboard uses it directly for charts and
tables. If the dataset grew substantially, the next optimisation would be a
paged windows endpoint or a server-side downsampling step, not a larger
client-side cache.

---

## 3. Frontend build

The production build is split into three chunks so the chart library does not
block the initial application shell:

| Chunk | Approx. size | Purpose |
|---|---:|---|
| `react-vendor` | 164 KB | React, React DOM, React Router |
| `charts` | 424 KB | Recharts and its d3 dependencies |
| `index` | 112 KB | Application pages and components |
| CSS | 24 KB | Global design system and responsive layout |

The complete JavaScript payload is roughly 700 KB uncompressed and about
206 KB gzip. That is acceptable for a portfolio dashboard, but it is larger
than a production analytics product would ship. A future improvement is lazy
loading each activity route and importing chart components per page.

The build is validated on every push and pull request by the
[`frontend-build`](../.github/workflows/ci.yml) job.

---

## 4. API design choices that affect latency

- Results are loaded from local JSON/CSV files; there is no database round trip.
- The loader caches nothing because the files are small. A future multi-user
  deployment should add a short-lived in-process cache keyed by file mtime.
- Chart endpoints reshape already-small result arrays. They do not rescan the
  source datasets.
- The frontend requests one activity document and derives tables locally. This
  keeps the API surface small and makes the dashboard fast on localhost.
- `/api/overview` reads `evidence/execution_status.json` only for the
  `data_as_of` field. It does not re-read every activity result.

---

## 5. Reproducibility and variance

Processing times vary with CPU, disk temperature, Python version and Docker
state. The stable values are correctness checks and headline counts:

- Hive: 9 queries, 90 result rows, 0 failures.
- Kafka: 2,000 produced, 2,000 consumed, 100 windows, 34 incidents.
- Flink: 12,000 events, 1,000 windows, 179 alerts, 8 episodes.
- MongoDB: 300 inserts, 4 indexes, 4 aggregations.
- Cloud: 10,000 logs, 105,735 pairs, 995 errors, 1 suspicious IP.

A rerun should reproduce those counts. Timing differences do not indicate a
functional regression.

---

## 6. Limitations

- No multi-node, multi-broker or distributed benchmark was run.
- No sustained load, concurrency or memory-pressure test was performed.
- Kafka and MongoDB are single-node Docker services without TLS or
  authentication.
- Hosted deployment (Vercel + Render) has not been executed; latency there will
  include network and cold-start effects.
- The dashboard is read-only and does not trigger activity runs.

For the measured correctness results, see [results.md](results.md). For the
future real-cluster work, see [roadmap.md](roadmap.md).
