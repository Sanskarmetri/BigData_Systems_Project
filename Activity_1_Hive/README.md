# Activity 1 — Hive Sales Analysis (HiveQL)

## Objective

Analyse a retail sales dataset with **HiveQL** the way a Hadoop/Hive analyst
would: external tables over delimited text files in the warehouse, aggregations,
a star-schema join, a window function and Hive's
`INSERT OVERWRITE DIRECTORY` result export.

## Files

| Path | Purpose |
|------|---------|
| `queries/sales_analysis.hql` | 16 HiveQL statements: 5 cluster-only (3×`SET`, `CREATE DATABASE`, `USE`), 2 external-table DDL, 9 analytical queries (Q1–Q9) |
| `src/generate_sales_data.py` | Deterministic dataset generator (seed 42) |
| `src/hive_simulator.py` | Statement-splitting HiveQL execution engine |
| `data/sales_data.csv` | 6 000 orders (fact table) — generated |
| `data/customers_dim.csv` | 450 customers (dimension table) — generated |
| `results/hive_results.json` | Full execution report (SQL, rows, timings, mode) |
| `results/Q*.csv` | One CSV per query |
| `results/revenue_by_channel/000000_0.csv` | Simulator's CSV-named part file from Q7 (real Hive writes a headerless `000000_0`) |
| `results/execution_log.txt` | Engine log of the last run |

## Execution mode (honest disclosure)

**Default: `SIMULATED`.** The `.hql` file is authentic HiveQL, but no
Hadoop/Hive cluster is used on this MacBook. `hive_simulator.py`:

1. splits the script into statements (quote- and comment-aware),
2. skips cluster-only statements (`SET`, `CREATE DATABASE`, `USE`),
3. maps each `LOCATION '…/<name>'` to `data/<name>.csv` and creates the table
   from the CSV with an embedded **DuckDB** engine,
4. translates Hive syntax to portable SQL (`NVL→COALESCE`,
   `CAST(x AS STRING)→VARCHAR`, db-qualifier stripping),
5. executes each query and records rows + timings.

`--real` mode talks to a live HiveServer2 when you provide one
(`pip install pyhive`, `HIVE_HOST=…`). Nothing in the project claims a
distributed run unless `results/hive_results.json` says `REAL_HIVE`.

## Run it

```bash
# from the project root (uses the shared .venv)
.venv/bin/python Activity_1_Hive/src/generate_sales_data.py --orders 6000   # optional (data already present)
.venv/bin/python Activity_1_Hive/src/hive_simulator.py
```

Expected console tail:

```
queries executed : 9
result rows      : 90
failed           : 0
```

## The queries

| ID | Analysis | Technique |
|----|----------|-----------|
| Q1 | Revenue by category | `GROUP BY` + `COUNT(DISTINCT …)` |
| Q2 | Monthly revenue trend | `SUBSTR(CAST(… AS STRING),1,7)` |
| Q3 | Top 10 products | `ORDER BY … LIMIT` |
| Q4 | Revenue by region | `GROUP BY` |
| Q5 | Average order value per payment method | `AVG/MIN/MAX` |
| Q6 | Loyal customers (≥ 8 orders) | `GROUP BY customer_id` + `HAVING COUNT(*) >= 8` |
| Q7 | Revenue by channel | `INSERT OVERWRITE DIRECTORY` (Hive part file) |
| Q8 | Revenue per customer segment | star-schema `JOIN` |
| Q9 | Category rank inside each region | `RANK() OVER (PARTITION BY …)` |
