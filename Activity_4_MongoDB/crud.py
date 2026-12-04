"""
Activity 4 - MongoDB CRUD & aggregation demo
============================================

Executes a complete CRUD + aggregation workload against the engine resolved by
database.py (live MongoDB when reachable, mongomock emulator otherwise - the
mode is written into every result file):

  CREATE  batch insert with schema validation
  READ    filters, projections, sorting, distinct, counted
  UPDATE  $set / $inc / upsert
  DELETE  filtered delete
  INDEX   compound + unique indexes
  AGGREGATE  pipelines: $group, $unwind, $bucket, $sort

    python3 crud.py                 # auto-detect engine
    python3 crud.py --sim           # force the mongomock emulator
    python3 crud.py --records 300   # document count

Outputs -> results/mongo_results.json, results/records_export.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from database import COLLECTION_NAME, close, get_database
from models.patient_record import (DIAGNOSES, build_patients, validate)

ACTIVITY_DIR = Path(__file__).resolve().parent
RESULTS_DIR = ACTIVITY_DIR / "results"
RESULTS_FILE = RESULTS_DIR / "mongo_results.json"


class Ops:
    """Simple operation counter used for the final report."""

    def __init__(self) -> None:
        self.inserted = 0
        self.found = 0
        self.updated = 0
        self.deleted = 0
        self.aggregations = 0
        self.rejected = 0
        self.indexes: list[str] = []
        self.notes: list[str] = []

    def as_dict(self) -> dict:
        return {
            "inserted": self.inserted,
            "found": self.found,
            "updated": self.updated,
            "deleted": self.deleted,
            "aggregations": self.aggregations,
            "validation_rejected": self.rejected,
            "notes": self.notes,
        }


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
def run_create(db, ops: Ops, record_count: int) -> list[dict]:
    coll = db[COLLECTION_NAME]
    coll.drop()                                        # idempotent demo run
    docs = build_patients(record_count)

    valid, invalid = [], []
    for doc in docs:
        (valid if not validate(doc) else invalid).append(doc)
    ops.rejected = len(invalid)

    started = time.perf_counter()
    for i in range(0, len(valid), 100):                # batches of 100 (bulkWrite)
        result = coll.insert_many(valid[i:i + 100], ordered=True)
        ops.inserted += len(result.inserted_ids)
    elapsed_ms = (time.perf_counter() - started) * 1000

    # deliberately insert one broken document to show validation is real
    broken = {"patient_id": "PT-9999", "age": "thirty", "ward": "Isolation"}
    errors = validate(broken)
    if errors:
        ops.notes.append(f"rejected invalid document: {'; '.join(errors)}")

    print(f"  CREATE  inserted={ops.inserted} rejected={ops.rejected} "
          f"batches={(len(valid) + 99) // 100} in {elapsed_ms:.1f} ms")
    return valid


# ---------------------------------------------------------------------------
# READ
# ---------------------------------------------------------------------------
def run_read(db, ops: Ops) -> dict:
    coll = db[COLLECTION_NAME]

    icu = list(coll.find({"ward": "ICU"}, {"_id": 0, "patient_id": 1, "name": 1,
                                           "age": 1, "length_of_stay": 1}).limit(5))
    ops.found += len(icu)

    complex_filter = {
        "age": {"$gte": 65},
        "diagnosis": {"$in": DIAGNOSES[:4]},
        "payment_status": "pending",
    }
    complex_rows = list(coll.find(complex_filter, {"_id": 0, "patient_id": 1,
                                                   "age": 1, "ward": 1,
                                                   "bill_amount": 1}).limit(5))
    ops.found += len(complex_rows)

    priciest = list(
        coll.find({}, {"_id": 0, "patient_id": 1, "name": 1, "bill_amount": 1})
        .sort("bill_amount", -1).limit(5)
    )
    ops.found += len(priciest)

    distinct_wards = coll.distinct("ward")
    count_all = coll.count_documents({})
    count_paid = coll.count_documents({"payment_status": "paid"})
    ops.found += count_all

    print(f"  READ    count={count_all} paid={count_paid} distinct_wards={len(distinct_wards)}")
    print(f"          find({{ward:ICU}}) -> {len(icu)} rows | complex filter -> "
          f"{len(complex_rows)} rows | top bill -> {priciest[0]['patient_id'] if priciest else '-'}")
    return {
        "icu_sample": icu,
        "complex_filter_sample": complex_rows,
        "top_by_bill": priciest,
        "distinct_wards": distinct_wards,
        "count_all": count_all,
        "count_paid": count_paid,
    }


# ---------------------------------------------------------------------------
# UPDATE
# ---------------------------------------------------------------------------
def run_update(db, ops: Ops) -> dict:
    coll = db[COLLECTION_NAME]

    res1 = coll.update_many(
        {"payment_status": "pending", "bill_amount": {"$gt": 20000}},
        {"$set": {"payment_status": "insurance"}},
    )
    ops.updated += res1.modified_count

    res2 = coll.update_one(
        {"patient_id": "PT-0001"},
        {"$set": {"doctor": "Dr. Alvarez", "tags": ["reviewed", "vip"]},
         "$inc": {"bill_amount": 150.0}},
    )
    ops.updated += res2.modified_count

    # upsert: create the document when it does not exist
    res3 = coll.update_one(
        {"patient_id": "PT-7777"},
        {"$setOnInsert": {"name": "Upsert Example", "age": 41, "ward": "General",
                          "diagnosis": ["Migraine"], "doctor": "Dr. Chen",
                          "admission_date": "2026-09-01", "discharge_date": None,
                          "length_of_stay": 0, "bill_amount": 0.0,
                          "payment_status": "pending", "allergies": [], "tags": []},
         "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )
    ops.updated += res3.modified_count + (1 if res3.upserted_id is not None else 0)
    print(f"  UPDATE  modified={res1.modified_count + res2.modified_count} upserted={int(res3.upserted_id is not None)}")
    return {
        "pending_to_insurance": res1.modified_count,
        "single_doc_update": res2.modified_count,
        "upserted": int(res3.upserted_id is not None),
    }


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
def run_delete(db, ops: Ops) -> dict:
    coll = db[COLLECTION_NAME]
    before = coll.count_documents({})

    # remove demo upsert + a handful of long-stay discharged patients
    res_demo = coll.delete_one({"patient_id": "PT-7777"})
    res_long = coll.delete_many(
        {"length_of_stay": {"$gte": 21}, "discharge_date": {"$ne": None}}
    )
    ops.deleted += res_demo.deleted_count + res_long.deleted_count
    after = coll.count_documents({})
    print(f"  DELETE  removed={ops.deleted} (before={before}, after={after})")
    return {"demo_doc": res_demo.deleted_count, "long_stay_discharged": res_long.deleted_count}


# ---------------------------------------------------------------------------
# INDEXES
# ---------------------------------------------------------------------------
def run_indexes(db, ops: Ops) -> list[dict]:
    coll = db[COLLECTION_NAME]
    coll.create_index([("ward", 1), ("admission_date", -1)], name="ward_admission")
    coll.create_index([("patient_id", 1)], unique=True, name="patient_id_unique")
    coll.create_index([("diagnosis", 1)], name="diagnosis")
    coll.create_index([("bill_amount", -1)], name="bill_amount_desc")

    ops.indexes = [idx["name"] for idx in coll.list_indexes()]
    print(f"  INDEX   {len(ops.indexes)} indexes: {', '.join(ops.indexes)}")
    return [{"name": idx["name"], "keys": idx.get("key", {})} for idx in coll.list_indexes()]


# ---------------------------------------------------------------------------
# AGGREGATIONS
# ---------------------------------------------------------------------------
def shape(rows, label_key: str, value_key: str) -> list[dict]:
    return [{"label": row[label_key], "value": row[value_key]} for row in rows]


def run_aggregations(db, ops: Ops) -> list[dict]:
    coll = db[COLLECTION_NAME]
    results: list[dict] = []

    # 1) average length of stay per ward
    pipeline = [
        {"$group": {"_id": "$ward", "avg_los": {"$avg": "$length_of_stay"},
                    "patients": {"$sum": 1}}},
        {"$sort": {"avg_los": -1}},
    ]
    rows = list(coll.aggregate(pipeline))
    results.append({
        "name": "Average length of stay by ward",
        "pipeline": pipeline,
        "rows": [{"label": r["_id"], "value": round(r["avg_los"], 1),
                  "patients": r["patients"]} for r in rows],
    })
    ops.aggregations += 1

    # 2) patients per diagnosis ($unwind the array field)
    pipeline = [
        {"$unwind": "$diagnosis"},
        {"$group": {"_id": "$diagnosis", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    rows = list(coll.aggregate(pipeline))
    results.append({
        "name": "Patients per diagnosis",
        "pipeline": pipeline,
        "rows": shape([{"label": r["_id"], "value": r["count"]} for r in rows],
                      "label", "value"),
    })
    ops.aggregations += 1

    # 3) patients per age band ($bucket)
    pipeline = [
        {"$bucket": {"groupBy": "$age", "boundaries": [0, 18, 35, 50, 65, 80, 121],
                     "default": "other",
                     "output": {"count": {"$sum": 1},
                                "avg_bill": {"$avg": "$bill_amount"}}}},
    ]
    rows = list(coll.aggregate(pipeline))
    results.append({
        "name": "Patients per age band",
        "pipeline": pipeline,
        "rows": [{"label": str(r["_id"]), "value": r["count"],
                  "avg_bill": round(r["avg_bill"], 2)} for r in rows],
    })
    ops.aggregations += 1

    # 4) billing by payment status
    pipeline = [
        {"$group": {"_id": "$payment_status", "total": {"$sum": "$bill_amount"},
                    "count": {"$sum": 1}}},
        {"$sort": {"total": -1}},
    ]
    rows = list(coll.aggregate(pipeline))
    results.append({
        "name": "Billing by payment status",
        "pipeline": pipeline,
        "rows": [{"label": r["_id"], "value": round(r["total"], 2),
                  "count": r["count"]} for r in rows],
    })
    ops.aggregations += 1

    for agg in results:
        print(f"  AGGR    {agg['name']:<40} -> {len(agg['rows'])} rows")
    return results


# ---------------------------------------------------------------------------
# Report + CLI
# ---------------------------------------------------------------------------
def build_report(mode: str, detail: str, engine: str, ops: Ops,
                 reads: dict, updates: dict, deletes: dict,
                 indexes: list[dict], aggs: list[dict],
                 samples: list[dict]) -> dict:
    return {
        "activity": "Activity 4 - MongoDB Records",
        "mode": mode,
        "mode_detail": detail,
        "engine": engine,
        "database": "hospital_db",
        "collection": COLLECTION_NAME,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "operations": ops.as_dict(),
        "reads": {k: v for k, v in reads.items() if not k.endswith("_sample") and k != "top_by_bill"},
        "read_samples": {k: v for k, v in reads.items() if k.endswith("_sample")},
        "updates": updates,
        "deletes": deletes,
        "indexes": indexes,
        "aggregations": aggs,
        "sample_documents": samples,
        "headline": (f"{ops.inserted} docs inserted, {ops.updated} updated, "
                     f"{ops.deleted} deleted, {ops.aggregations} aggregations"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Activity 4 - MongoDB CRUD demo")
    parser.add_argument("--sim", action="store_true", help="force mongomock emulator")
    parser.add_argument("--records", type=int, default=300)
    args = parser.parse_args()

    db, mode, detail = get_database(force_sim=args.sim)
    engine = "MongoDB" if mode == "REAL_MONGODB" else "mongomock"

    print("=" * 78)
    print("Activity 4 - MongoDB CRUD & aggregation")
    print(f"MODE: {mode} | {detail[:60]}")
    print("=" * 78)

    ops = Ops()
    run_create(db, ops, args.records)
    reads = run_read(db, ops)
    updates = run_update(db, ops)
    deletes = run_delete(db, ops)
    indexes = run_indexes(db, ops)
    aggs = run_aggregations(db, ops)

    coll = db[COLLECTION_NAME]
    samples = list(coll.find({}, {"_id": 0}).limit(20))

    _, mode, detail = get_database()
    from database import connection_info

    report = build_report(mode, detail, connection_info()["engine"], ops, reads,
                          updates, deletes, indexes, aggs, samples)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with RESULTS_FILE.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False, default=str)
    with (RESULTS_DIR / "records_export.json").open("w", encoding="utf-8") as fh:
        json.dump(list(coll.find({}, {"_id": 0})), fh, indent=2, ensure_ascii=False,
                  default=str)

    print("-" * 78)
    print(f"mode      : {mode}")
    print(f"headline  : {report['headline']}")
    print(f"report    : {RESULTS_FILE.relative_to(ACTIVITY_DIR.parent)}")
    print("=" * 78)
    close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
