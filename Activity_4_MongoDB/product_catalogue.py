"""
Activity 4 - MongoDB E-Commerce Product Catalogue
=================================================

The assignment activity is an E-Commerce Product Catalogue.  This program runs
the complete CRUD + index + aggregation workload against the engine resolved by
database.py: a REAL MongoDB server when reachable, otherwise the clearly
labelled mongomock emulator.  The mode is written into the result files.

    python3 product_catalogue.py                # auto-detect engine, 300 products
    python3 product_catalogue.py --sim          # force labelled mongomock fallback
    python3 product_catalogue.py --count 300

Outputs -> results/product_catalogue_results.json, results/product_documents.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("MONGO_DB_NAME", "ecommerce_db")

from database import close, connection_info, get_database  # noqa: E402
from models.product import build_products, validate  # noqa: E402

ACTIVITY_DIR = Path(__file__).resolve().parent
RESULTS_DIR = ACTIVITY_DIR / "results"
RESULTS_FILE = RESULTS_DIR / "product_catalogue_results.json"
DOCUMENTS_FILE = RESULTS_DIR / "product_documents.json"
COLLECTION = "products"


def run_create(db, count: int) -> tuple[list[dict], dict]:
    coll = db[COLLECTION]
    coll.drop()                                   # idempotent demonstration run
    docs = build_products(count)
    valid, invalid = [], []
    for doc in docs:
        (invalid if validate(doc) else valid).append(doc)

    started = time.perf_counter()
    for i in range(0, len(valid), 100):
        coll.insert_many(valid[i:i + 100], ordered=True)
    elapsed_ms = (time.perf_counter() - started) * 1000

    # deliberately rejected document: proves validation is actually enforced
    broken = {"sku": 12345, "name": "Broken", "category": "Unknown",
              "price": -5, "stock": "many", "rating": 9.9,
              "tags": "not-a-list", "status": "missing", "warehouse": "NOWHERE"}
    broken_errors = validate(broken)
    stats = {
        "inserted": len(valid),
        "validation_rejected": len(invalid),
        "batches": (len(valid) + 99) // 100,
        "insert_ms": round(elapsed_ms, 1),
        "intentional_bad_document_errors": broken_errors,
    }
    print(f"  CREATE  inserted={stats['inserted']} rejected={len(invalid)} "
          f"batches={stats['batches']} in {elapsed_ms:.1f} ms")
    print(f"  VALIDATE rejected bad document with {len(broken_errors)} errors")
    return valid, stats


def run_read(db) -> dict:
    coll = db[COLLECTION]
    electronics = list(coll.find(
        {"category": "Electronics", "price": {"$gte": 1000}},
        {"_id": 0, "sku": 1, "name": 1, "price": 1, "stock": 1},
    ).sort("price", -1).limit(5))
    top_rated = list(coll.find(
        {"status": "active", "rating": {"$gte": 4.5}, "stock": {"$gte": 10}},
        {"_id": 0, "sku": 1, "name": 1, "rating": 1, "reviews": 1},
    ).sort([("rating", -1), ("reviews", -1)]).limit(5))
    brands = coll.distinct("brand")
    count = coll.count_documents({"status": "active"})
    stats = {
        "filtered_electronics": electronics,
        "top_rated_active": top_rated,
        "distinct_brands": sorted(brands),
        "active_products": count,
        "documents_read": len(electronics) + len(top_rated),
    }
    print(f"  READ    filtered={len(electronics)} top_rated={len(top_rated)} "
          f"distinct_brands={len(brands)} active={count}")
    return stats


def run_update(db) -> dict:
    coll = db[COLLECTION]
    restock = coll.update_many(
        {"status": "active", "stock": {"$lt": 20}},
        {"$set": {"replenish": True, "status": "active"}},
    )
    sale = coll.update_one({"sku": "SKU-0001"},
                           {"$inc": {"stock": -1, "reviews": 1},
                            "$set": {"last_event": "purchase"}})
    upsert = coll.update_one(
        {"sku": "SKU-9999"},
        {"$set": {"name": "Aurora Limited Edition", "category": "Electronics",
                  "brand": "Aurora", "price": 9999.0, "stock": 5, "rating": 5.0,
                  "reviews": 0, "tags": ["premium", "new"], "status": "active",
                  "warehouse": "BLR-WH1", "added_on": "2026-09-30",
                  "replenish": True},
         "$setOnInsert": {"created_by": "catalogue-upsert"}},
        upsert=True,
    )
    stats = {
        "update_many_modified": restock.modified_count,
        "update_one_modified": sale.modified_count,
        "upserted_id": str(upsert.upserted_id) if upsert.upserted_id else None,
    }
    print(f"  UPDATE  modified={stats['update_many_modified'] + sale.modified_count} "
          f"upserted={stats['upserted_id'] is not None}")
    return stats


def run_delete(db) -> dict:
    coll = db[COLLECTION]
    one = coll.delete_one({"sku": "SKU-9998"})
    many = coll.delete_many({"status": "archived", "stock": 0})
    stats = {"delete_one": one.deleted_count, "delete_many": many.deleted_count}
    print(f"  DELETE  removed={stats['delete_one'] + stats['delete_many']} "
          f"(one={stats['delete_one']}, many={stats['delete_many']})")
    return stats


def run_indexes(db) -> dict:
    coll = db[COLLECTION]
    names = [
        coll.create_index([("sku", 1)], unique=True, name="sku_unique"),
        coll.create_index([("category", 1), ("price", -1)], name="category_price"),
        coll.create_index([("brand", 1)], name="brand"),
        coll.create_index([("status", 1)], name="status"),
    ]
    print(f"  INDEX   {len(names)} indexes: {', '.join(names)}")
    return {"created": names, "total_including_id": len(list(coll.index_information()))}


def run_aggregations(db) -> dict:
    coll = db[COLLECTION]
    pipelines = {
        "avg_price_and_reviews_by_category": [
            {"$group": {"_id": "$category", "products": {"$sum": 1},
                        "avg_price": {"$avg": "$price"},
                        "total_reviews": {"$sum": "$reviews"}}},
            {"$sort": {"avg_price": -1}},
        ],
        "inventory_by_brand": [
            {"$group": {"_id": "$brand", "products": {"$sum": 1},
                        "stock": {"$sum": "$stock"}, "avg_rating": {"$avg": "$rating"}}},
            {"$sort": {"stock": -1}},
        ],
        "warehouse_distribution": [
            {"$group": {"_id": "$warehouse", "products": {"$sum": 1},
                        "avg_price": {"$avg": "$price"}}},
            {"$sort": {"products": -1}},
        ],
        "products_by_price_band": [
            {"$bucket": {"groupBy": "$price",
                         "boundaries": [0, 1000, 5000, 10000, 25000, 1000000],
                         "default": "other",
                         "output": {"products": {"$sum": 1},
                                    "avg_rating": {"$avg": "$rating"}}}},
        ],
    }
    results = {}
    for name, pipeline in pipelines.items():
        rows = list(coll.aggregate(pipeline))
        results[name] = {"pipeline": pipeline, "rows": rows}
    print(f"  AGGR    {len(results)} pipelines: {', '.join(results)}")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Activity 4 - E-Commerce Product Catalogue")
    parser.add_argument("--sim", action="store_true", help="force mongomock emulator")
    parser.add_argument("--count", type=int, default=300, help="number of products")
    args = parser.parse_args()

    db, mode, mode_detail = get_database(force_sim=args.sim)
    info = connection_info()
    print("=" * 78)
    print("Activity 4 - MongoDB E-Commerce Product Catalogue")
    print(f"MODE: {mode} | {info.get('engine', '')}")
    print("=" * 78)

    started = time.perf_counter()
    valid, create = run_create(db, args.count)
    read = run_read(db)
    update = run_update(db)
    delete = run_delete(db)
    indexes = run_indexes(db)
    aggregations = run_aggregations(db)
    wall_ms = (time.perf_counter() - started) * 1000

    report = {
        "activity": "Activity 4 - MongoDB E-Commerce Product Catalogue",
        "mode": mode,
        "mode_detail": mode_detail,
        "engine": info.get("engine"),
        "uri": info.get("uri"),
        "database": info.get("database"),
        "collection": COLLECTION,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "operations": {
            "create": create,
            "read": read,
            "update": update,
            "delete": delete,
            "indexes": indexes,
        },
        "aggregations": aggregations,
        "timings": {"workload_ms": round(wall_ms, 1)},
        "headline": (f"{create['inserted']} products inserted, "
                     f"{update['update_many_modified'] + update['update_one_modified']} updated, "
                     f"{delete['delete_one'] + delete['delete_many']} deleted, "
                     f"{len(aggregations)} aggregation pipelines"),
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with RESULTS_FILE.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    with DOCUMENTS_FILE.open("w", encoding="utf-8") as fh:
        sample = list(db[COLLECTION].find({}, {"_id": 0}).limit(10))
        json.dump(sample, fh, indent=2, ensure_ascii=False)

    print(f"  TIME    workload {wall_ms:.1f} ms")
    print(f"mode      : {mode}")
    print(f"report    : {RESULTS_FILE.relative_to(RESULTS_DIR.parent.parent)}")
    close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
