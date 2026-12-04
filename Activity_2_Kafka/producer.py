"""
Activity 2 - Kafka producer
===========================

Publishes the traffic event stream produced by traffic_simulator.py to:

  * REAL Kafka broker (localhost:9092) when one is reachable and the
    `kafka-python` client is installed  -> mode "REAL_KAFKA"
  * otherwise a clearly-labelled LOCAL FILE BROKER that mimics a Kafka topic
    (append-only JSONL segment + END sentinel)        -> mode "SIMULATED"

Mode is auto-detected; force one with --real / --sim.

    python3 producer.py --count 2000            # auto-detect
    python3 producer.py --sim --count 2000      # force file-broker simulation
    python3 producer.py --real                  # force real broker
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
from pathlib import Path

from traffic_simulator import RESULTS_DIR, generate_events

BROKER_DIR = RESULTS_DIR / "broker"
TOPIC_FILE = BROKER_DIR / "traffic_events.jsonl"
END_MARKER = {"__control__": "END"}
STATS_FILE = RESULTS_DIR / "producer_stats.json"


# ---------------------------------------------------------------------------
# Mode detection
# ---------------------------------------------------------------------------
def broker_reachable(bootstrap: str, timeout: float = 1.5) -> bool:
    host, _, port = bootstrap.partition(":")
    try:
        with socket.create_connection((host or "localhost", int(port or 9092)), timeout):
            return True
    except OSError:
        return False


def kafka_client_available() -> bool:
    try:  # noqa: F401
        import kafka  # type: ignore

        return True
    except ImportError:
        return False


def resolve_mode(args: argparse.Namespace) -> str:
    if args.sim:
        return "SIMULATED"
    if args.real:
        if not broker_reachable(args.bootstrap):
            sys.exit(f"--real requested but no broker at {args.bootstrap}. "
                     f"Start it with: docker compose up -d kafka")
        if not kafka_client_available():
            sys.exit("--real requested but kafka-python is not installed. "
                     "Run: .venv/bin/pip install kafka-python")
        return "REAL_KAFKA"
    if broker_reachable(args.bootstrap) and kafka_client_available():
        return "REAL_KAFKA"
    return "SIMULATED"


# ---------------------------------------------------------------------------
# Publishers
# ---------------------------------------------------------------------------
def publish_to_file_broker(count: int, seed: int, rate: float) -> dict:
    """Append events to a local JSONL 'topic segment' (simulated broker)."""
    BROKER_DIR.mkdir(parents=True, exist_ok=True)
    tmp = TOPIC_FILE.with_suffix(".tmp")
    started = time.perf_counter()
    written = 0
    delay = 1.0 / rate if rate > 0 else 0.0
    with tmp.open("w", encoding="utf-8") as fh:
        for event in generate_events(count, seed):
            fh.write(json.dumps(event) + "\n")
            written += 1
            if delay:
                time.sleep(delay)
        fh.write(json.dumps(END_MARKER) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    tmp.replace(TOPIC_FILE)          # atomic publish, like a committed segment
    elapsed = time.perf_counter() - started
    return {
        "events_published": written,
        "duration_sec": round(elapsed, 3),
        "throughput_events_per_sec": round(written / elapsed, 1) if elapsed else 0,
        "end_marker_sent": True,
    }


def cluster_evidence(bootstrap: str) -> dict:
    """Independent proof that a live broker answered the metadata request."""
    try:
        from kafka.admin import KafkaAdminClient  # type: ignore

        admin = KafkaAdminClient(bootstrap_servers=bootstrap, client_id="bds-audit")
        try:
            desc = admin.describe_cluster()
        finally:
            admin.close()
        return {
            "cluster_id": desc.get("cluster_id"),
            "controller_id": desc.get("controller_id"),
            "brokers": desc.get("brokers"),
            "source": "kafka.admin.KafkaAdminClient.describe_cluster()",
        }
    except Exception as exc:  # metadata is evidence, never a reason to fail the run
        return {"error": f"cluster metadata unavailable: {exc}"}


def publish_to_real_kafka(count: int, seed: int, rate: float, args: argparse.Namespace) -> dict:
    """Publish to a live Kafka topic."""
    from kafka import KafkaProducer  # type: ignore
    from kafka.serializer import JsonSerializer  # type: ignore

    producer = KafkaProducer(
        bootstrap_servers=args.bootstrap,
        acks=1,
        retries=3,
        value_serializer=JsonSerializer(),
    )
    started = time.perf_counter()
    delay = 1.0 / rate if rate > 0 else 0.0
    sent = 0
    for event in generate_events(count, seed):
        producer.send(args.topic, value=event)
        sent += 1
        if delay:
            time.sleep(delay)
    producer.send(args.topic, value=END_MARKER)
    producer.flush(timeout=30)
    producer.close()
    elapsed = time.perf_counter() - started
    return {
        "events_published": sent,
        "duration_sec": round(elapsed, 3),
        "throughput_events_per_sec": round(sent / elapsed, 1) if elapsed else 0,
        "end_marker_sent": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Activity 2 - Kafka producer")
    parser.add_argument("--count", type=int, default=2000, help="events to publish")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--rate", type=float, default=0.0,
                        help="max events/second (0 = unlimited)")
    parser.add_argument("--bootstrap", default=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"))
    parser.add_argument("--topic", default=os.getenv("KAFKA_TOPIC", "traffic_events"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--real", action="store_true", help="force real Kafka broker")
    mode.add_argument("--sim", action="store_true", help="force simulated file broker")
    args = parser.parse_args()

    detected = resolve_mode(args)

    print("=" * 78)
    print("Activity 2 - Kafka producer")
    print(f"MODE: {'REAL_KAFKA @ ' + args.bootstrap if detected == 'REAL_KAFKA' else 'SIMULATED (local file broker)'}")
    print("=" * 78)

    if detected == "REAL_KAFKA":
        stats = publish_to_real_kafka(args.count, args.seed, args.rate, args)
        stats.update(
            mode="REAL_KAFKA",
            mode_detail=f"Produced to live Kafka topic '{args.topic}' at {args.bootstrap}",
            broker=args.bootstrap,
            topic=args.topic,
            broker_evidence=cluster_evidence(args.bootstrap),
        )
    else:
        stats = publish_to_file_broker(args.count, args.seed, args.rate)
        stats.update(
            mode="SIMULATED",
            mode_detail=(
                "No reachable Kafka broker / client library - events appended to a "
                "local file-based topic that mimics Kafka partition semantics "
                "(append-only segment + END sentinel). NOT a real distributed broker."
            ),
            broker=f"file://{TOPIC_FILE}",
            topic="traffic_events",
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with STATS_FILE.open("w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)

    print(f"published : {stats['events_published']} events")
    print(f"throughput: {stats['throughput_events_per_sec']} events/s")
    print(f"mode      : {stats['mode']}")
    print(f"stats     : {STATS_FILE.relative_to(RESULTS_DIR.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
