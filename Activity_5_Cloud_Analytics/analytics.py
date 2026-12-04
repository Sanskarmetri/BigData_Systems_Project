"""
Activity 5 - Cloud log analytics (MapReduce-style pipeline)
===========================================================

MODE: SIMULATED by default - a faithful local MapReduce execution:

    PHASE 1 (MAP)       : the parsed log is split into N chunks; N worker
                          processes parse/emit intermediate <key, value> pairs
    PHASE 2 (SHUFFLE)   : pairs are grouped by key (by metric)
    PHASE 3 (REDUCE)    : per-key aggregation -> final analytics

Executed with Python multiprocessing on this MacBook - it demonstrates the
MapReduce programming model but does NOT run on a Hadoop/YARN cluster.

The optional Spark prototype is intentionally disabled: it was incomplete and
could overwrite the verified results with a partial report. `--spark` now fails
loudly; the default MapReduce emulation is the submitted implementation.

    python3 analytics.py                 # local MapReduce emulation
    python3 analytics.py --mappers 4     # worker-process count

Outputs -> results/analytics_results.json, results/top_pages.csv,
           results/hourly_traffic.csv, results/status_distribution.csv,
           results/top_ips.csv, results/mapreduce_intermediate_sample.json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import multiprocessing as mp
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parent
DATA_DIR = ACTIVITY_DIR / "data"
RESULTS_DIR = ACTIVITY_DIR / "results"
PARSED_CSV = DATA_DIR / "parsed_logs.csv"
RESULTS_FILE = RESULTS_DIR / "analytics_results.json"

MODE = "SIMULATED"
MODE_DETAIL = (
    "Local MapReduce-style pipeline: 3 phases (map -> shuffle -> reduce) over "
    "Python multiprocessing worker processes. Emulates the MapReduce model; "
    "NOT executed on a Hadoop/YARN/Spark cluster."
)


# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
def load_rows() -> list[dict]:
    if not PARSED_CSV.exists():
        from log_processor import main as process_logs

        process_logs()
    with PARSED_CSV.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        row["status"] = int(row["status"])
        row["bytes"] = int(row["bytes"])
        row["is_error"] = int(row["is_error"])
        row["is_bot"] = int(row["is_bot"])          # CSV strings! "0" would be truthy
        row["is_api"] = int(row["is_api"])
        row["hour"] = int(row["hour"])
    return rows


def split_chunks(rows: list[dict], n: int) -> list[list[dict]]:
    # ceil division keeps the number of splits <= the requested mapper count
    size = max(1, math.ceil(len(rows) / n))
    return [rows[i:i + size] for i in range(0, len(rows), size)]


# ---------------------------------------------------------------------------
# PHASE 1 - MAP (runs in worker processes)
# ---------------------------------------------------------------------------
def map_chunk(chunk: list[dict]) -> list[tuple[str, str, int]]:
    """Emit intermediate <metric, key, value> pairs for one input split."""
    emitted: list[tuple[str, str, int]] = []
    for row in chunk:
        path = row["path"]
        hour_bucket = row["timestamp_iso"][:13]          # 2026-09-24T07
        emitted.append(("url", path, 1))
        emitted.append(("url_bytes", path, row["bytes"]))
        emitted.append(("status", str(row["status"]), 1))
        emitted.append(("status_class", row["status_class"], 1))
        emitted.append(("ip", row["ip"], 1))
        emitted.append(("hour", hour_bucket, 1))
        emitted.append(("hour_bytes", hour_bucket, row["bytes"]))
        emitted.append(("ua_family", row["ua_family"], 1))
        emitted.append(("asset", row["asset_class"], 1))
        emitted.append(("method", row["method"], 1))
        if row["is_error"]:
            emitted.append(("error_ip", row["ip"], 1))
            emitted.append(("error_status", str(row["status"]), 1))
            emitted.append(("hour_errors", hour_bucket, 1))
        if row["is_bot"]:
            emitted.append(("bot_ip", row["ip"], 1))
    return emitted


# ---------------------------------------------------------------------------
# PHASE 2 + 3 - SHUFFLE & REDUCE (main process)
# ---------------------------------------------------------------------------
def shuffle_reduce(partials: list[list[tuple[str, str, int]]]) -> dict[str, dict[str, int]]:
    grouped: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for partial in partials:
        for metric, key, value in partial:
            grouped[metric][key] += value
    return {metric: dict(values) for metric, values in grouped.items()}


def run_mapreduce(rows: list[dict], mappers: int) -> tuple[dict, dict]:
    chunks = split_chunks(rows, mappers)
    started = time.perf_counter()

    partials: list[list[tuple[str, str, int]]]
    executor = "single_process"
    if mappers > 1:
        try:
            ctx = mp.get_context("fork") if sys.platform != "win32" else mp.get_context()
            with ctx.Pool(processes=len(chunks)) as pool:
                partials = pool.map(map_chunk, chunks)
            executor = "multiprocessing"
        except Exception:                                # pragma: no cover
            partials = [map_chunk(c) for c in chunks]
            executor = "serial_fallback"
    else:
        partials = [map_chunk(c) for c in chunks]
    map_ms = (time.perf_counter() - started) * 1000

    reduce_started = time.perf_counter()
    reduced = shuffle_reduce(partials)
    reduce_ms = (time.perf_counter() - reduce_started) * 1000

    intermediate_records = sum(len(p) for p in partials)
    stats = {
        "framework": "local MapReduce emulation (multiprocessing)"
        if executor == "multiprocessing" else "local MapReduce emulation (single process)",
        "executor": executor,
        "mappers": len(chunks),
        "mapper_workers": [f"worker-{i + 1} (pid chunk)" for i in range(len(chunks))],
        "reducers": 1,
        "input_splits": len(chunks),
        "intermediate_records": intermediate_records,
        "distinct_keys": {m: len(v) for m, v in reduced.items()},
        "map_ms": round(map_ms, 2),
        "shuffle_reduce_ms": round(reduce_ms, 2),
        "wall_time_ms": round((time.perf_counter() - started) * 1000, 2),
        "records_per_sec": round(len(rows) / ((map_ms + reduce_ms) / 1000), 1)
        if map_ms + reduce_ms > 0 else 0,
    }
    return reduced, stats


# ---------------------------------------------------------------------------
# Analytics over the reduced data
# ---------------------------------------------------------------------------
def pct(part: int | float, whole: int) -> float:
    return round(100.0 * part / whole, 2) if whole else 0.0


def build_analytics(rows: list[dict], reduced: dict, mr_stats: dict) -> dict:
    requests = len(rows)
    status_counts = reduced.get("status", {})
    errors = sum(int(v) for k, v in status_counts.items() if k.startswith(("4", "5")))
    bytes_by_url = reduced.get("url_bytes", {})
    bytes_total = sum(bytes_by_url.values())
    hour_counts = reduced.get("hour", {})
    hour_bytes = reduced.get("hour_bytes", {})
    hour_errors = reduced.get("hour_errors", {})
    ip_counts = reduced.get("ip", {})
    ip_errors = reduced.get("error_ip", {})

    top_pages = [
        {"url": url, "hits": hits, "bytes": bytes_by_url.get(url, 0)}
        for url, hits in sorted(reduced.get("url", {}).items(), key=lambda kv: -kv[1])
    ][:12]

    hourly_traffic = [
        {
            "hour": hour,
            "requests": hour_counts.get(hour, 0),
            "bytes": hour_bytes.get(hour, 0),
            "errors": hour_errors.get(hour, 0),
        }
        for hour in sorted(hour_counts)
    ]

    status_distribution = [
        {"status": int(status), "count": count, "pct": pct(count, requests)}
        for status, count in sorted(status_counts.items(), key=lambda kv: -kv[1])
    ]
    class_counts: dict[str, int] = defaultdict(int)
    for status, count in status_counts.items():
        class_counts[status[0] + "xx"] += count
    status_classes = [
        {"class": cls, "count": count, "pct": pct(count, requests)}
        for cls, count in sorted(class_counts.items(), key=lambda kv: -kv[1])
    ]

    top_ips = [
        {
            "ip": ip,
            "requests": count,
            "errors": ip_errors.get(ip, 0),
            "error_rate": pct(ip_errors.get(ip, 0), count),
        }
        for ip, count in sorted(ip_counts.items(), key=lambda kv: -kv[1])
    ][:12]

    ua_counts = reduced.get("ua_family", {})
    user_agents = [
        {"family": family, "count": count, "pct": pct(count, requests)}
        for family, count in sorted(ua_counts.items(), key=lambda kv: -kv[1])
    ]

    asset_counts = reduced.get("asset", {})
    asset_mix = [
        {"asset": asset, "count": count, "pct": pct(count, requests)}
        for asset, count in sorted(asset_counts.items(), key=lambda kv: -kv[1])
    ]

    # anomalies: IPs with heavy 4xx/5xx activity (scan / credential stuffing)
    anomalies = [
        {
            "ip": ip,
            "failed_requests": count,
            "total_requests": ip_counts.get(ip, 0),
            "note": "possible credential-guessing or scanning - "
                    "review access logs / apply rate limiting",
        }
        for ip, count in sorted(ip_errors.items(), key=lambda kv: -kv[1])
        if count >= 20
    ]

    error_peak = max(hourly_traffic, key=lambda h: h["errors"], default=None)

    return {
        "activity": "Activity 5 - Cloud Log Analytics",
        "mode": MODE,
        "mode_detail": MODE_DETAIL,
        "engine": "Python multiprocessing MapReduce (map -> shuffle -> reduce)",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset": {
            "log_file": "Activity_5_Cloud_Analytics/data/web_access_logs.log",
            "parsed_file": "Activity_5_Cloud_Analytics/data/parsed_logs.csv",
            "rows": requests,
            "date_range": [hourly_traffic[0]["hour"], hourly_traffic[-1]["hour"]]
            if hourly_traffic else [],
        },
        "totals": {
            "requests": requests,
            "bytes_served": bytes_total,
            "gb_served": round(bytes_total / 1e9, 3),
            "avg_response_bytes": round(bytes_total / requests, 1) if requests else 0,
            "unique_ips": len(ip_counts),
            "unique_urls": len(reduced.get("url", {})),
            "errors": errors,
            "error_rate_pct": pct(errors, requests),
            "bot_share_pct": pct(sum(reduced.get("bot_ip", {}).values()), requests),
            "api_share_pct": pct(sum(
                count for url, count in reduced.get("url", {}).items()
                if url.startswith("/api/")), requests),
        },
        "status_distribution": status_distribution,
        "status_classes": status_classes,
        "hourly_traffic": hourly_traffic,
        "top_pages": top_pages,
        "top_ips": top_ips,
        "user_agents": user_agents,
        "asset_mix": asset_mix,
        "anomalies": anomalies,
        "error_peak": error_peak,
        "mapreduce": mr_stats,
        "headline": (f"{requests} log lines analysed in "
                     f"{mr_stats.get('wall_time_ms', 0)} ms "
                     f"({mr_stats.get('mappers', 1)} mappers)"),
    }


def write_csv_outputs(report: dict) -> None:
    def write(name: str, data: list[dict]) -> None:
        if not data:
            return
        with (RESULTS_DIR / name).open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(data[0].keys()))
            writer.writeheader()
            writer.writerows(data)

    write("top_pages.csv", report["top_pages"])
    write("hourly_traffic.csv", report["hourly_traffic"])
    write("status_distribution.csv", report["status_distribution"])
    write("top_ips.csv", report["top_ips"])


def dump_intermediate_sample(rows: list[dict]) -> None:
    """Persist a sample of the MAP phase output (the shuffle input)."""
    sample = map_chunk(rows[:5])
    with (RESULTS_DIR / "mapreduce_intermediate_sample.json").open("w", encoding="utf-8") as fh:
        json.dump(
            [{"metric": m, "key": k, "value": v} for m, k, v in sample[:40]],
            fh, indent=2,
        )


# ---------------------------------------------------------------------------
# Optional REAL local Spark execution
# ---------------------------------------------------------------------------
def run_spark(rows: list[dict], report: dict) -> dict:  # pragma: no cover - optional
    """Same aggregation on a real local Apache Spark session (needs pyspark)."""
    try:
        from pyspark.sql import SparkSession
        from pyspark.sql import functions as F
    except ImportError as exc:
        raise SystemExit(
            "SPARK requested but 'pyspark' is not installed.\n"
            "  .venv/bin/pip install pyspark      (~330 MB, needs Java 17+ = present)\n"
            "The default SIMULATED MapReduce mode needs no Spark installation."
        ) from exc

    spark = (
        SparkSession.builder.appName("activity5-cloud-log-analytics")
        .master("local[*]")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    started = time.perf_counter()
    df = spark.createDataFrame([{k: row[k] for k in
                                 ("ip", "timestamp_iso", "path", "status", "bytes",
                                  "is_error", "ua_family", "asset_class")}
                                for row in rows])
    top_pages = (df.groupBy("path").count().orderBy(F.desc("count"))
                   .limit(12).collect())
    status_dist = (df.groupBy("status").count().orderBy(F.desc("count")).collect())
    hourly = (df.groupBy(F.substring("timestamp_iso", 1, 13).alias("hour"))
                  .count().orderBy("hour").collect())
    spark.stop()
    elapsed_ms = (time.perf_counter() - started) * 1000

    report["mode"] = "REAL_SPARK_LOCAL"
    report["mode_detail"] = (
        "Executed by a real local Apache Spark session (pyspark, master=local[*])"
    )
    report["engine"] = "Apache Spark (local[*])"
    report["top_pages"] = [{"url": r["path"], "hits": r["count"]} for r in top_pages]
    report["status_distribution"] = [
        {"status": int(r["status"]), "count": r["count"]} for r in status_dist]
    report["hourly_traffic"] = [{"hour": r["hour"], "requests": r["count"]} for r in hourly]
    report["mapreduce"] = {
        "framework": "Apache Spark (local[*])",
        "wall_time_ms": round(elapsed_ms, 2),
        "mappers": 1,
        "reducers": 1,
        "intermediate_records": len(rows),
    }
    report["headline"] = f"{len(rows)} log lines analysed by Spark in {elapsed_ms:.0f} ms"
    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Activity 5 - cloud log analytics")
    parser.add_argument("--mappers", type=int, default=min(4, os.cpu_count() or 2),
                        help="number of map worker processes")
    parser.add_argument("--spark", action="store_true",
                        help="run on a real local Spark session (requires pyspark)")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print("Activity 5 - Cloud log analytics")
    print(f"MODE: {'REAL_SPARK_LOCAL (pyspark)' if args.spark else 'SIMULATED (MapReduce emulation)'}")
    print("=" * 78)

    rows = load_rows()
    print(f"  input    : {len(rows)} parsed log records from {PARSED_CSV.name}")

    if args.spark:
        raise SystemExit(
            "The optional --spark path is not part of this submission: the included\n"
            "prototype replaces only some metrics and would write a self-contradictory\n"
            "report. Run without --spark for the fully implemented, clearly labelled\n"
            "local MapReduce execution."
        )

    reduced, mr_stats = run_mapreduce(rows, max(1, args.mappers))
    report = build_analytics(rows, reduced, mr_stats)
    write_csv_outputs(report)
    dump_intermediate_sample(rows)
    print(f"  map      : {mr_stats['mappers']} workers -> "
          f"{mr_stats['intermediate_records']} intermediate pairs "
          f"in {mr_stats['map_ms']} ms")
    print(f"  reduce   : {mr_stats['distinct_keys']} key spaces "
          f"in {mr_stats['shuffle_reduce_ms']} ms")

    with RESULTS_FILE.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    t = report["totals"]
    print(f"  KPIs     : requests={t['requests']} bytes={t['gb_served']}GB "
          f"errors={t['error_rate_pct']}% unique_ips={t['unique_ips']}")
    print(f"  anomalies: {len(report['anomalies'])} suspicious IPs flagged")
    print(f"  report   : {RESULTS_FILE.relative_to(ACTIVITY_DIR.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
