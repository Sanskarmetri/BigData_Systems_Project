"""
Activity 2 - Kafka consumer & windowed aggregation
==================================================

Reads the traffic topic (real Kafka or the simulated local file broker),
then performs streaming aggregation:

  * tumbling 60-second windows (avg / min speed, congestion, incidents)
  * per-road-segment statistics
  * congestion & incident detection
  * consumer throughput

    python3 consumer.py                 # auto-detect mode (run AFTER producer)
    python3 consumer.py --sim           # force file-broker mode
    python3 consumer.py --real          # consume from the live broker

Outputs -> results/stream_results.json, results/window_aggregates.csv,
           results/segment_stats.csv, results/topic_traffic_events.jsonl
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from producer import (  # mode detection shared with the producer
    END_MARKER,
    TOPIC_FILE,
    broker_reachable,
    kafka_client_available,
    resolve_mode,
)
from traffic_simulator import RESULTS_DIR

WINDOW_SECONDS = 60
STREAM_RESULTS = RESULTS_DIR / "stream_results.json"


# ---------------------------------------------------------------------------
# Event sources
# ---------------------------------------------------------------------------
def read_file_broker(wait_sec: float = 15.0):
    """Poll the simulated topic until the producer writes the END sentinel."""
    deadline = time.time() + wait_sec
    while time.time() < deadline:
        if TOPIC_FILE.exists():
            with TOPIC_FILE.open("r", encoding="utf-8") as fh:
                lines = fh.readlines()
            if lines and json.loads(lines[-1]).get("__control__") == "END":
                for line in lines:
                    event = json.loads(line)
                    if event.get("__control__") == "END":
                        break
                    yield event
                return
        time.sleep(0.25)
    raise TimeoutError(
        f"no committed segment after {wait_sec}s - run producer.py first "
        f"(looked for {TOPIC_FILE})"
    )


def read_real_kafka(bootstrap: str, topic: str, idle_wait: float = 6.0):
    """Consume a live topic until the END sentinel or the idle timeout."""
    from kafka import KafkaConsumer  # type: ignore
    from kafka.serializer import JsonSerializer  # type: ignore

    # unique group id -> every run re-reads the topic from the beginning
    consumer = KafkaConsumer(
        bootstrap_servers=bootstrap,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        group_id=f"bdp-traffic-consumer-{int(time.time())}",
        consumer_timeout_ms=int(idle_wait * 1000),
        value_deserializer=JsonSerializer(),
    )
    consumer.subscribe([topic])
    try:
        for record in consumer:
            event = record.value
            if isinstance(event, dict) and event.get("__control__") == "END":
                # The sentinel can land in any partition; skip it and let the
                # idle timeout confirm that every partition has been drained.
                continue
            yield event
    finally:
        consumer.close()


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------
def aggregate(events: list[dict]) -> dict:
    """Window + segment aggregation over the consumed stream."""
    windows: dict[int, dict] = {}
    segments: dict[str, dict] = {}
    incidents: list[dict] = []
    speeds: list[float] = []

    for event in events:
        epoch = float(event["epoch"])
        speed = float(event["speed_kmh"])
        speeds.append(speed)

        # --- tumbling window -------------------------------------------
        bucket = int(epoch // WINDOW_SECONDS) * WINDOW_SECONDS
        win = windows.setdefault(
            bucket,
            {"_speeds": [], "events": 0, "heavy": 0, "incidents": 0},
        )
        win["events"] += 1
        win["_speeds"].append(speed)
        win["heavy"] += event["congestion"] == "heavy"
        win["incidents"] += bool(event["incident"])

        # --- keyed segment state ---------------------------------------
        seg = segments.setdefault(
            event["road_segment"],
            {"events": 0, "_speeds": [], "incidents": 0, "heavy": 0},
        )
        seg["events"] += 1
        seg["_speeds"].append(speed)
        seg["incidents"] += bool(event["incident"])
        seg["heavy"] += event["congestion"] == "heavy"

        if event["incident"]:
            incidents.append(
                {
                    "event_id": event["event_id"],
                    "ts": event["ts"],
                    "road_segment": event["road_segment"],
                    "speed_kmh": speed,
                    "weather": event["weather"],
                    "severity": "critical" if speed < 15 else "high",
                }
            )

    window_rows = []
    for bucket in sorted(windows):
        win = windows[bucket]
        start = datetime.fromtimestamp(bucket, tz=timezone.utc)
        window_rows.append(
            {
                "window_start": start.isoformat().replace("+00:00", "Z"),
                "window_end": datetime.fromtimestamp(
                    bucket + WINDOW_SECONDS, tz=timezone.utc
                ).isoformat().replace("+00:00", "Z"),
                "events": win["events"],
                "avg_speed_kmh": round(sum(win["_speeds"]) / len(win["_speeds"]), 1),
                "min_speed_kmh": round(min(win["_speeds"]), 1),
                "heavy_congestion_events": win["heavy"],
                "incidents": win["incidents"],
            }
        )

    segment_rows = []
    for name in sorted(segments):
        seg = segments[name]
        segment_rows.append(
            {
                "road_segment": name,
                "events": seg["events"],
                "avg_speed_kmh": round(sum(seg["_speeds"]) / len(seg["_speeds"]), 1),
                "min_speed_kmh": round(min(seg["_speeds"]), 1),
                "congestion_ratio": round(seg["heavy"] / seg["events"], 3),
                "incidents": seg["incidents"],
            }
        )
    segment_rows.sort(key=lambda r: r["avg_speed_kmh"])

    return {
        "windows": window_rows,
        "segment_stats": segment_rows,
        "incidents": sorted(incidents, key=lambda i: i["speed_kmh"]),
        "overall": {
            "events": len(events),
            "avg_speed_kmh": round(sum(speeds) / len(speeds), 1) if speeds else 0,
            "min_speed_kmh": round(min(speeds), 1) if speeds else 0,
            "congested_share": round(
                sum(1 for s in speeds if s < 25) / len(speeds), 3
            ) if speeds else 0,
        },
    }


def write_csvs(agg: dict) -> None:
    for name, rows in (
        ("window_aggregates.csv", agg["windows"]),
        ("segment_stats.csv", agg["segment_stats"]),
    ):
        if not rows:
            continue
        with (RESULTS_DIR / name).open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Activity 2 - Kafka consumer")
    parser.add_argument("--bootstrap", default=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"))
    parser.add_argument("--topic", default=os.getenv("KAFKA_TOPIC", "traffic_events"))
    parser.add_argument("--wait", type=float, default=20.0,
                        help="seconds to wait for the producer (file-broker mode)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--real", action="store_true")
    mode.add_argument("--sim", action="store_true")
    args = parser.parse_args()

    # resolve_mode() is written for producer args; reuse it with the same fields
    detected = resolve_mode(args)

    print("=" * 78)
    print("Activity 2 - Kafka consumer")
    print(f"MODE: {'REAL_KAFKA @ ' + args.bootstrap if detected == 'REAL_KAFKA' else 'SIMULATED (local file broker)'}")
    print("=" * 78)

    started = time.perf_counter()
    broker_evidence = {}
    if detected == "REAL_KAFKA":
        events = list(read_real_kafka(args.bootstrap, args.topic))
        broker = args.bootstrap
        from producer import cluster_evidence

        broker_evidence = cluster_evidence(args.bootstrap)
        mode_detail = (
            f"Consumed from live Kafka topic '{args.topic}' at {args.bootstrap}"
        )
    else:
        events = list(read_file_broker(args.wait))
        broker = f"file://{TOPIC_FILE}"
        mode_detail = (
            "No reachable Kafka broker - consumed from a local file-based topic "
            "(append-only JSONL segment). NOT a real distributed broker."
        )
    consume_sec = time.perf_counter() - started

    if detected == "REAL_KAFKA" and not events:
        raise SystemExit(
            "REAL_KAFKA mode consumed 0 events. The topic may be empty or the idle\n"
            "timeout too short. Run producer.py first; refusing to overwrite the\n"
            "verified results with an empty report."
        )

    print(f"consumed  : {len(events)} events in {consume_sec:.2f}s")

    # keep an auditable dump of the consumed topic
    with (RESULTS_DIR / "topic_traffic_events.jsonl").open("w", encoding="utf-8") as fh:
        for event in events:
            fh.write(json.dumps(event) + "\n")

    agg = aggregate(events)
    write_csvs(agg)

    producer_stats = {}
    stats_path = RESULTS_DIR / "producer_stats.json"
    if stats_path.exists():
        producer_stats = json.loads(stats_path.read_text(encoding="utf-8"))

    report = {
        "activity": "Activity 2 - Kafka Traffic Stream",
        "mode": detected,
        "mode_detail": mode_detail,
        "broker": broker,
        "topic": args.topic,
        "broker_evidence": broker_evidence,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "producer": producer_stats,
        "consumer": {
            "events_consumed": len(events),
            "duration_sec": round(consume_sec, 3),
            "throughput_events_per_sec": round(len(events) / consume_sec, 1)
            if consume_sec else 0,
            "window_seconds": WINDOW_SECONDS,
        },
        "windows": agg["windows"],
        "segment_stats": agg["segment_stats"],
        "incidents": agg["incidents"],
        "overall": agg["overall"],
        "headline": f"{len(events)} events streamed across {len(agg['windows'])} time windows",
    }

    with STREAM_RESULTS.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    print(f"windows   : {len(agg['windows'])} x {WINDOW_SECONDS}s")
    print(f"incidents : {len(agg['incidents'])}")
    print(f"mode      : {detected}")
    print(f"report    : {STREAM_RESULTS.relative_to(RESULTS_DIR.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
