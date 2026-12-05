# API Reference

The FastAPI service is a **read-only result API**. It loads the JSON and CSV
artefacts written by the five activities and never recomputes a metric or starts
a processing job.

- Local base URL: `http://127.0.0.1:8000`
- Interactive docs: `http://127.0.0.1:8000/docs`
- OpenAPI schema: `http://127.0.0.1:8000/openapi.json`
- Source: [`backend/`](../backend/)

---

## 1. Conventions

### Execution mode

Every activity document includes:

| Field | Meaning |
|---|---|
| `mode` | `REAL_KAFKA`, `REAL_MONGODB`, `SIMULATED`, or `UNKNOWN` |
| `mode_detail` | Human-readable explanation of the engine that produced the result |
| `status` | `ok` for a stored run, or `not_run` when the result file is absent |

The dashboard displays these fields directly. It does not infer or upgrade a
mode.

### Missing results

If an activity has not produced its result file, the endpoint returns HTTP 200
with a `not_run` document rather than an empty success payload:

```json
{
  "activity": "Activity_1_Hive",
  "status": "not_run",
  "message": "No results found at ... Run the activity first.",
  "mode": "UNKNOWN",
  "mode_detail": "Activity has not been executed yet."
}
```

This lets the frontend show an explicit empty state instead of pretending the
activity succeeded.

### Errors

Unknown routes, query IDs or chart names return a normal FastAPI error:

```json
{ "detail": "Unknown chart 'nope'. Available: category, monthly, region, channel" }
```

---

## 2. System endpoints

### `GET /api/health`

Liveness and readiness probe used by deployments and local checks.

```json
{
  "status": "ok",
  "service": "bigdata-systems-api",
  "version": "1.1.0",
  "server_time": 1796446498.31,
  "port": 8000
}
```

### `GET /api/overview`

Compact status used by the dashboard landing page.

```json
{
  "generated_at": "2026-12-05T10:20:00",
  "loaded_at": "2026-12-05T10:20:00",
  "data_as_of": "2026-12-02T12:32:41+05:30",
  "source": "stored_result_json",
  "runs": { "Hive / HiveQL": "20261202_123235_32680" },
  "activities": [
    {
      "key": "hive",
      "activity": "Apache Hive / HiveQL - Supermarket Sales Analysis",
      "mode": "SIMULATED",
      "mode_detail": "Authentic HiveQL translated to DuckDB",
      "status": "ok",
      "headline": "9 queries, 90 result rows"
    }
  ],
  "summary": { "total": 5, "ready": 5, "real": 2, "simulated": 3 }
}
```

`data_as_of` comes from `evidence/execution_status.json`; `loaded_at` is when
the API read the result files. The distinction is intentional.

---

## 3. Activity endpoints

Each activity router exposes the full document, a summary, list endpoints and
pre-shaped chart data.

### 3.1 Hive — `/api/hive`

| Endpoint | Returns |
|---|---|
| `GET /api/hive` | Full execution report: queries, SQL, rows, timings |
| `GET /api/hive/summary` | Engine, dataset sizes, timings and query count |
| `GET /api/hive/queries` | Every executed HiveQL statement |
| `GET /api/hive/queries/{id}` | One statement, for example `Q1` |
| `GET /api/hive/chart/category` | Revenue by product category |
| `GET /api/hive/chart/monthly` | Revenue by month |
| `GET /api/hive/chart/region` | Revenue by region |
| `GET /api/hive/chart/channel` | Revenue share by sales channel |

### 3.2 Kafka — `/api/kafka`

| Endpoint | Returns |
|---|---|
| `GET /api/kafka` | Producer, consumer, windows, segments, incidents |
| `GET /api/kafka/summary` | Broker, topic and producer/consumer counters |
| `GET /api/kafka/windows` | 60-second tumbling-window aggregates |
| `GET /api/kafka/segments` | Per-road-segment aggregates |
| `GET /api/kafka/incidents` | Detected congestion incidents |
| `GET /api/kafka/chart/windows` | Window series for charts |
| `GET /api/kafka/chart/segments` | Segment series for charts |

### 3.3 Flink — `/api/flink`

| Endpoint | Returns |
|---|---|
| `GET /api/flink` | Full job document: windows, alerts, episodes |
| `GET /api/flink/summary` | Job, window and stream metadata |
| `GET /api/flink/alerts?severity=critical` | Optional severity filter |
| `GET /api/flink/windows?patient_id=P004` | Optional patient filter |
| `GET /api/flink/chart/alerts_by_type` | Alert counts grouped by type |
| `GET /api/flink/chart/alerts_by_severity` | Alert counts grouped by severity |

### 3.4 MongoDB — `/api/mongo`

| Endpoint | Returns |
|---|---|
| `GET /api/mongo` | Legacy hospital CRUD demonstration |
| `GET /api/mongo/catalogue` | Submitted e-commerce catalogue workload |
| `GET /api/mongo/catalogue/summary` | Engine, operations and headline |
| `GET /api/mongo/catalogue/aggregations` | Four aggregation pipelines |
| `GET /api/mongo/catalogue/chart/{chart}` | `category`, `brand`, `warehouse`, `price_bands` |
| `GET /api/mongo/documents?limit=5` | Projected legacy sample documents |
| `GET /api/mongo/aggregations` | Legacy aggregation list |

The product catalogue is the submitted Activity 4 dataset. The legacy hospital
workload remains available but is clearly separated in the UI.

### 3.5 Cloud analytics — `/api/analytics` and `/api/cloud`

The `/api/cloud` prefix is an alias used by the demo commands and report.

| Endpoint | Returns |
|---|---|
| `GET /api/analytics` | Full log-analytics document |
| `GET /api/analytics/summary` | Dataset, totals and MapReduce statistics |
| `GET /api/analytics/hourly` | Requests and errors per hour |
| `GET /api/analytics/status` | HTTP status distribution |
| `GET /api/analytics/top-pages?limit=10` | Most requested pages |
| `GET /api/analytics/mapreduce` | Mapper, shuffle and reducer timings |
| `GET /api/analytics/chart/{chart}` | `hourly`, `status`, `top_pages`, `top_ips`, `user_agents` |

---

## 4. CORS

Allowed origins are controlled by `CORS_ORIGINS` (comma-separated). Local
development defaults to Vite ports 5173 and 4173 plus port 3000.

For deployment, set the exact frontend origin:

```bash
CORS_ORIGINS=https://your-frontend.vercel.app
```

Do not use `*` for a credentialed or production API. This API does not set
cookies, but an explicit allow-list is still the safer default.

---

## 5. Frontend client contract

The React client is in [`frontend/src/api/client.js`](../frontend/src/api/client.js).
It uses:

```text
baseURL = VITE_API_BASE_URL || /api
```

Locally, Vite proxies `/api` to `http://127.0.0.1:8000`. On Vercel, set
`VITE_API_BASE_URL` to the Render service origin plus `/api`.

The client converts network failures into user-facing messages and leaves error
handling to the page components. No API key is required because the dataset is
public and read-only.
