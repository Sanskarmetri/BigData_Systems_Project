# Activity 5 — Cloud Log Analytics (MapReduce-style)

## Objective

Analyse a week of cloud web-server access logs with a **MapReduce-style
pipeline**: parse the raw log (map-side ETL), then run map → shuffle → reduce
phases over multiprocessing workers to produce KPIs, distributions and
anomaly reports.

## Files

| Path | Purpose |
|------|---------|
| `generate_logs.py` | Dataset generator: 10 000 lines in Apache Combined Log Format |
| `log_processor.py` | Parser/ETL: raw `.log` → normalised `data/parsed_logs.csv` |
| `analytics.py` | MapReduce pipeline (map → shuffle → reduce) + KPI report |
| `data/web_access_logs.log` | Raw Combined Log Format dataset (7 days) — generated |
| `data/web_access_logs.csv` | Same records as CSV (coursework format) — generated |
| `data/parsed_logs.csv` | Normalised parse output (derived fields) — generated |
| `results/analytics_results.json` | Full report (KPIs, distributions, MapReduce stats) |
| `results/top_pages.csv`, `hourly_traffic.csv`, `status_distribution.csv`, `top_ips.csv` | Chart-ready CSVs |
| `results/mapreduce_intermediate_sample.json` | Sample of the MAP-phase key/value pairs |

## Execution mode (honest disclosure)

**Default: `SIMULATED`** — a faithful local MapReduce emulation:

* **MAP**: the parsed log is split into N input splits; N worker processes
  each emit intermediate `<metric, key, value>` pairs (`map_chunk`).
* **SHUFFLE**: pairs are grouped by key in the main process.
* **REDUCE**: per-key aggregation produces the final counters.

It demonstrates the MapReduce programming model on this MacBook and does
**not** run on a Hadoop/YARN cluster — `analytics_results.json` states this.

The optional `--spark` path was incomplete, so it is now **disabled with an
explicit error** instead of producing a fake Spark report. The default job is
the labelled local MapReduce simulation recorded in
`results/analytics_results.json`.

## Run it

```bash
cd Activity_5_Cloud_Analytics
../.venv/bin/python generate_logs.py --lines 10000   # optional (data already present)
../.venv/bin/python log_processor.py                 # parse 10 000 lines
../.venv/bin/python analytics.py --mappers 4         # map -> shuffle -> reduce
```

Expected console tail:

```
map      : 4 workers -> <intermediate pairs> in <timing> ms
KPIs     : requests=<line count> bytes=<GB> errors=<rate> unique_ips=<count>
anomalies: <n> suspicious IP(s) flagged

The exact numbers are read from results/analytics_results.json; they change
when the log generator line count is changed.
```

## Dataset shape

* 7 days (2026-09-24 → 2026-09-30), diurnal traffic curve,
* static assets, JSON API traffic, crawlers (Googlebot/bingbot/curl),
* a deployment window (day 3, 03:00 UTC) producing a 5xx burst,
* **one IP (`203.0.113.66`) launching a 120-request credential-guessing
  burst** against `/api/v1/auth/login` — flagged by the anomaly detector and
  asserted by `tests/test_activities.py`.

## Outputs used by the dashboard

`totals` (requests, bytes, error rate, bot/API share), `status_distribution`,
`hourly_traffic` (requests + errors per hour), `top_pages`, `top_ips`,
`user_agents`, `asset_mix`, `anomalies` and the `mapreduce` execution stats
(mappers, intermediate pairs, map/reduce timings).
