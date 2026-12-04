# Activity 4 — MongoDB E-Commerce Product Catalogue

## Aim

Implement a real document-oriented product catalogue for an e-commerce
application, then use MongoDB CRUD operations, queries, aggregation pipelines
and indexes to support catalogue browsing, brand/category analysis and
inventory monitoring.

## What was changed

The original Activity 4 implementation stored **patient records**. That domain
did not match the required activity title, **MongoDB – E-Commerce Product
Catalogue**. The old workload is retained as a clearly labelled *legacy /
optional* module, but the primary Activity 4 workload is now
`product_catalogue.py`.

## Files

| File | Purpose |
|---|---|
| `models/product.py` | Product document schema, validation and deterministic sample-data generator. |
| `product_catalogue.py` | **Primary workload**: MongoDB load, CRUD, queries, four aggregation pipelines, four indexes and JSON result export. |
| `database.py` | Connection resolver: real MongoDB when reachable, labelled `mongomock` fallback otherwise. |
| `crud.py` | **Legacy / optional** patient-record CRUD and aggregation workload. |
| `models/patient_record.py` | **Legacy / optional** patient schema. |
| `results/product_catalogue_results.json` | Executed primary-workload report. |
| `results/product_documents.json` | Sample exported product documents. |
| `results/mongo_results.json`, `results/records_export.json` | Legacy patient-record results. |

## Software / services

The workload uses a real MongoDB deployment when `127.0.0.1:27017` is
reachable. Docker Compose provides `bdp-mongo`; a locally installed `mongod`
may also be used. The generated result records the server version actually
used, so no MongoDB version is claimed without evidence. The submitted run
records `REAL_MONGODB`. If no server is reachable, the clearly labelled
`mongomock` fallback records `SIMULATED`.

## Dataset

`models/product.py` deterministically generates 300 product documents with
fixed SKUs, categories, brands, prices, stock, ratings, review counts, tags,
warehouse locations and timestamps. Rerunning the workload yields the same
figures.

## Run

From the repository root, with the virtual environment active:

```bash
python Activity_4_MongoDB/product_catalogue.py --count 300
```

Or simply:

```bash
./run_activity.sh 4
```

The command loads the catalogue into MongoDB, runs the workload and writes:

```text
Activity_4_MongoDB/results/product_catalogue_results.json
Activity_4_MongoDB/results/product_documents.json
```

Force the labelled simulation fallback for testing only:

```bash
python Activity_4_MongoDB/product_catalogue.py --sim
```

Legacy patient-record workload:

```bash
python Activity_4_MongoDB/crud.py --records 300
python Activity_4_MongoDB/crud.py --sim     # optional labelled fallback
```

## Queries and aggregations implemented

The primary product-catalogue workload implements:

1. CREATE — insert 300 validated products in batches of 100 and reject one
   deliberately malformed document with all validation errors reported.
2. READ — filtered Electronics query with price threshold, projection, sort and
   limit.
3. READ — top-rated active products with compound sort and projection.
4. READ — `distinct("brand")` and `count_documents({"status": "active"})`.
5. UPDATE — `update_many` restock flag, `update_one` purchase mutation and an
   upsert with `$setOnInsert`.
6. DELETE — filtered `delete_one` and `delete_many`.
7. `$group` + `$sort` aggregation for average price and reviews by category.
8. `$group` + `$sort` aggregation for inventory by brand.
9. `$group` + `$sort` aggregation for warehouse distribution.
10. `$bucket` aggregation for price-band analysis.

Four indexes are created: `sku_unique`, `category_price`, `brand` and `status`.
The names are recorded in the result JSON.

## Result verification

`results/product_catalogue_results.json` records the MongoDB server version,
URI, database/collection names, document count, CRUD outputs, aggregation
pipelines, indexes and the execution mode. The submitted evidence reports
`REAL_MONGODB`; a `SIMULATED` result is clearly identified if the fallback was
used.

The required Terminal capture for this activity is:

```text
screenshots/13_terminal_mongodb.png
```
