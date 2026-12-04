"""
Activity 3 - Flink patient-vitals processing job
================================================

MODE: SIMULATED by default - the job mirrors Apache Flink's DataStream
programming model in pure Python and runs on this MacBook:

    source -> keyBy(patient_id) -> TumblingEventTimeWindows(60s)
           -> window aggregation -> KeyedProcessFunction (alert rules, state)
           -> sink (JSON / CSV)

Semantics implemented faithfully: event-time windows, watermark-based window
firing (a window closes when the watermark passes its end), keyed state and
timer-free episode tracking. NO real Flink cluster is claimed in this mode.

The optional PyFlink prototype is present for study but `--real` is disabled:
it is incomplete and must never overwrite the verified simulated result files.

    python3 flink_processor.py                 # simulated (default, fully implemented)
    python3 flink_processor.py --real          # fails loudly with an explanation

Outputs -> results/flink_results.json, results/window_stats.csv,
           results/alerts.json, results/alerts.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from patient_simulator import RESULTS_DIR, STREAM_FILE, generate_vitals, write_stream

WINDOW_SIZE_SEC = 60
JOB_NAME = "patient-vitals-monitoring"
RESULTS_FILE = RESULTS_DIR / "flink_results.json"

# Clinical alert rules (metric evaluated on the closed window aggregate)
THRESHOLDS: dict[str, dict] = {
    "tachycardia":  {"metric": "avg_heart_rate",   "op": ">",  "value": 120.0, "unit": "bpm",  "critical": 150.0},
    "bradycardia":  {"metric": "min_heart_rate",   "op": "<",  "value": 50.0,  "unit": "bpm",  "critical": 40.0},
    "hypoxia":      {"metric": "min_spo2",         "op": "<",  "value": 90.0,  "unit": "%",    "critical": 85.0},
    "hypotension":  {"metric": "min_systolic_bp",  "op": "<",  "value": 90.0,  "unit": "mmHg", "critical": 70.0},
    "hyperthermia": {"metric": "max_temperature",  "op": ">=", "value": 39.0,  "unit": "C",    "critical": 40.0},
    "tachypnea":    {"metric": "max_resp_rate",    "op": ">=", "value": 24.0,  "unit": "/min", "critical": 35.0},
}


def violates(rule: dict, value: float) -> bool:
    if rule["op"] == ">":
        return value > rule["value"]
    if rule["op"] == ">=":
        return value >= rule["value"]
    if rule["op"] == "<":
        return value < rule["value"]
    return value <= rule["value"]


def is_critical(rule: dict, value: float) -> bool:
    crit = rule.get("critical")
    if crit is None:
        return False
    if rule["op"] in (">", ">="):
        return value >= crit
    return value <= crit


# ---------------------------------------------------------------------------
# Stream source
# ---------------------------------------------------------------------------
def load_stream(max_wait_sec: float = 0.0) -> list[dict]:
    """Load the vitals stream, generating it first when it does not exist."""
    if not STREAM_FILE.exists():
        print(f"[flink] stream missing - generating {STREAM_FILE.name} ...")
        write_stream(12000, 11, STREAM_FILE)
    events = []
    with STREAM_FILE.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    events.sort(key=lambda e: e["epoch"])   # event time order
    return events


def flink_rest_alive(url: str, timeout: float = 2.0) -> bool:
    import socket
    from urllib.parse import urlparse

    parsed = urlparse(url)
    try:
        with socket.create_connection((parsed.hostname, parsed.port or 8081), timeout):
            return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Windowed dataflow (keyBy -> tumbling event-time windows -> keyed process fn)
# ---------------------------------------------------------------------------
def run_job(events: list[dict]) -> tuple[list[dict], list[dict], dict]:
    """
    Execute the simulated Flink job.

    Watermark model: watermark = maximum event time observed so far; every
    window whose end is <= watermark is fired (closed) in chronological order
    - identical firing semantics to Flink's event-time tumbling windows.
    """
    pending: dict[tuple[str, int], list[dict]] = {}
    window_stats: list[dict] = []
    alerts: list[dict] = []
    watermark = float("-inf")

    def fire_due() -> None:
        due = sorted(
            (key for key in pending if (key[1] + WINDOW_SIZE_SEC) <= watermark),
            key=lambda key: key[1],
        )
        for key in due:
            rows = pending.pop(key)
            stats = _aggregate_window(key[0], key[1], rows)
            window_stats.append({k: v for k, v in stats.items() if k != "_raw"})
            alerts.extend(_evaluate_rules(stats))   # KeyedProcessFunction

    for event in events:
        watermark = max(watermark, float(event["epoch"]))
        fire_due()
        bucket = int(float(event["epoch"]) // WINDOW_SIZE_SEC) * WINDOW_SIZE_SEC
        key = (event["patient_id"], bucket)
        pending.setdefault(key, []).append(event)

    watermark = float("inf")
    fire_due()                                       # final watermark flush

    patients = {e["patient_id"] for e in events}
    meta = {
        "events_processed": len(events),
        "patients": len(patients),
        "keyed_streams": len(patients),
        "windows_fired": len(window_stats),
        "windows_pending": len(pending),
    }
    return window_stats, alerts, meta


def _aggregate_window(patient_id: str, window_start: int, rows: list[dict]) -> dict:
    def col(name: str) -> list[float]:
        return [float(r[name]) for r in rows]

    start_iso = datetime.fromtimestamp(window_start, tz=timezone.utc).isoformat().replace("+00:00", "Z")
    # Keep unrounded aggregates for rule evaluation so a borderline value such
    # as SpO2 89.96 is not rounded to 90.0 and silently stop being an alert.
    raw = {
        "avg_heart_rate": sum(col("heart_rate")) / len(rows),
        "min_heart_rate": min(col("heart_rate")),
        "max_heart_rate": max(col("heart_rate")),
        "min_spo2": min(col("spo2")),
        "min_systolic_bp": min(col("systolic_bp")),
        "max_temperature": max(col("temperature")),
        "max_resp_rate": max(col("resp_rate")),
    }
    return {
        "patient_id": patient_id,
        "ward": rows[0].get("ward", ""),
        "window_start": start_iso,
        "window_end": datetime.fromtimestamp(
            window_start + WINDOW_SIZE_SEC, tz=timezone.utc
        ).isoformat().replace("+00:00", "Z"),
        "readings": len(rows),
        "avg_heart_rate": round(raw["avg_heart_rate"], 1),
        "min_heart_rate": round(raw["min_heart_rate"], 1),
        "max_heart_rate": round(raw["max_heart_rate"], 1),
        "min_spo2": round(raw["min_spo2"], 1),
        "min_systolic_bp": round(raw["min_systolic_bp"], 1),
        "max_temperature": round(raw["max_temperature"], 2),
        "max_resp_rate": round(raw["max_resp_rate"], 1),
        "_raw": raw,
    }


def _evaluate_rules(stats: dict) -> list[dict]:
    """Alert rules evaluated on the unrounded closed-window aggregate."""
    raw = stats.get("_raw", stats)
    found = []
    for alert_type, rule in THRESHOLDS.items():
        value = float(raw[rule["metric"]])
        if violates(rule, value):
            severity = "critical" if is_critical(rule, value) else "warning"
            found.append(
                {
                    "patient_id": stats["patient_id"],
                    "ward": stats["ward"],
                    "type": alert_type,
                    "severity": severity,
                    "metric": rule["metric"],
                    "value": value,
                    "threshold": rule["value"],
                    "unit": rule["unit"],
                    "window_start": stats["window_start"],
                }
            )
    return found


def build_episodes(alerts: list[dict]) -> list[dict]:
    """Merge consecutive same-type alerts per patient into clinical episodes.

    A gap in a patient/type window sequence closes the current episode and
    starts a new one; disjoint episodes are both preserved in the output.
    """
    episodes: list[dict] = []
    current: dict[tuple[str, str], dict] = {}
    previous: dict[tuple[str, str], str] = {}
    for alert in sorted(alerts, key=lambda a: a["window_start"]):
        key = (alert["patient_id"], alert["type"])
        ep = current.get(key)
        if ep is None or previous.get(key) != alert["window_start"]:
            ep = {
                "patient_id": alert["patient_id"],
                "type": alert["type"],
                "severity": alert["severity"],
                "start": alert["window_start"],
                "end": alert["window_start"],
                "windows": 1,
                "peak_value": alert["value"],
            }
            episodes.append(ep)
            current[key] = ep
        else:
            ep["windows"] += 1
            ep["end"] = alert["window_start"]
            ep["severity"] = "critical" if alert["severity"] == "critical" else ep["severity"]
            op = THRESHOLDS.get(ep["type"], {}).get("op", ">")
            ep["peak_value"] = (
                min(ep["peak_value"], alert["value"]) if op == "<"
                else max(ep["peak_value"], alert["value"])
            )
        previous[key] = _next_window(alert["window_start"])
    return sorted(episodes, key=lambda e: (e["start"], e["patient_id"], e["type"]))


def _next_window(iso_ts: str) -> str:
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    return datetime.fromtimestamp(
        dt.timestamp() + WINDOW_SIZE_SEC, tz=timezone.utc
    ).isoformat().replace("+00:00", "Z")


def _write_outputs(window_stats: list[dict], alerts: list[dict]) -> None:
    if window_stats:
        with (RESULTS_DIR / "window_stats.csv").open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(window_stats[0].keys()))
            writer.writeheader()
            writer.writerows(window_stats)
    if alerts:
        with (RESULTS_DIR / "alerts.csv").open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(alerts[0].keys()))
            writer.writeheader()
            writer.writerows(alerts)
    with (RESULTS_DIR / "alerts.json").open("w", encoding="utf-8") as fh:
        json.dump(alerts, fh, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Optional REAL Flink execution (pyflink / MiniCluster)
# ---------------------------------------------------------------------------
def run_real_job(events: list[dict], stream_file: Path) -> dict:  # pragma: no cover
    """
    Submit the same pipeline to a real Apache Flink runtime via PyFlink.
    Requires: pip install apache-flink  (Java 17+ already present on this Mac)
    """
    try:
        from pyflink.datastream import StreamExecutionEnvironment
        from pyflink.datastream.window import TumblingEventTimeWindows
        from pyflink.common.time import Time
        from pyflink.common.typeinfo import Types
    except ImportError as exc:
        raise SystemExit(
            "REAL Flink requested but 'apache-flink' (pyflink) is not installed.\n"
            "  .venv/bin/pip install apache-flink\n"
            "(The default SIMULATED mode needs no Flink installation.)"
        ) from exc

    if not flink_rest_alive(os.getenv("FLINK_REST_URL", "http://localhost:8081")):
        raise SystemExit(
            "REAL Flink requested but no cluster answered on FLINK_REST_URL.\n"
            "  docker compose --profile bigdata up -d flink-jobmanager flink-taskmanager"
        )

    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(2)

    def parse(line: str):                       # source function
        row = json.loads(line)
        return (
            row["patient_id"],
            int(row["epoch"] // WINDOW_SIZE_SEC) * WINDOW_SIZE_SEC,
            float(row["heart_rate"]),
        )

    stream = env.read_text_file(str(stream_file)).map(
        parse, output_type=Types.TUPLE([Types.STRING(), Types.INT(), Types.DOUBLE()])
    )
    keyed = stream.key_by(lambda t: t[0], key_type=Types.STRING())
    windowed = keyed.window(TumblingEventTimeWindows.of(Time.seconds(WINDOW_SIZE_SEC))).reduce(
        lambda a, b: (a[0], a[1], (a[2] + b[2]) / 2)
    )
    windowed.print()
    env.execute(JOB_NAME)
    return {"submitted_to": os.getenv("FLINK_REST_URL", "http://localhost:8081")}


# ---------------------------------------------------------------------------
# Report + CLI
# ---------------------------------------------------------------------------
def build_report(mode: str, mode_detail: str, meta: dict, window_stats: list[dict],
                 alerts: list[dict], episodes: list[dict], wall_ms: float) -> dict:
    alert_counts: dict[str, int] = defaultdict(int)
    severity_counts: dict[str, int] = defaultdict(int)
    for alert in alerts:
        alert_counts[alert["type"]] += 1
        severity_counts[alert["severity"]] += 1

    return {
        "activity": "Activity 3 - Flink Patient Monitoring",
        "mode": mode,
        "mode_detail": mode_detail,
        "engine": "Apache Flink DataStream API (in-process simulation)" if mode == "SIMULATED"
                  else "Apache Flink runtime (PyFlink)",
        "job_name": JOB_NAME,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window": {"type": "tumbling", "time_characteristic": "event_time",
                   "size_sec": WINDOW_SIZE_SEC},
        "stream": meta,
        "window_stats": window_stats,
        "alerts": alerts,
        "episodes": episodes,
        "alert_counts": dict(alert_counts),
        "severity_counts": dict(severity_counts),
        "thresholds": THRESHOLDS,
        "timings": {
            "wall_time_ms": round(wall_ms, 2),
            "events_per_sec": round(meta["events_processed"] / (wall_ms / 1000), 1)
            if wall_ms > 0 else 0,
        },
        "headline": (f"{meta['events_processed']} vitals processed, "
                     f"{len(alerts)} window alerts, {len(episodes)} episodes"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Activity 3 - Flink windowed processing")
    parser.add_argument("--real", action="store_true",
                        help="disabled: incomplete PyFlink prototype (fails loudly)")
    parser.add_argument("--regen", action="store_true",
                        help="regenerate the patient stream first")
    parser.add_argument("--count", type=int, default=12000, help="stream size when regenerating")
    args = parser.parse_args()

    if args.regen or not STREAM_FILE.exists():
        write_stream(args.count, 11, STREAM_FILE)

    events = load_stream()
    print("=" * 78)
    print("Activity 3 - Flink patient vitals monitoring")
    print(f"MODE: {'REAL_FLINK (pyflink)' if args.real else 'SIMULATED (Flink dataflow emulation)'}")
    print(f"stream: {len(events)} events | window: tumbling {WINDOW_SIZE_SEC}s event-time")
    print("=" * 78)

    if args.real:
        raise SystemExit(
            "REAL Flink submission is not part of this laptop submission. The optional\n"
            "PyFlink path is a partial prototype and would write an empty report over\n"
            "the verified simulated results; it is disabled on purpose. Run without\n"
            "--real to execute the fully implemented, clearly-labelled SIMULATED job."
        )

    started = time.perf_counter()
    window_stats, alerts, meta = run_job(events)
    episodes = build_episodes(alerts)
    mode = "SIMULATED"
    mode_detail = (
        "Flink DataStream semantics (keyBy -> event-time tumbling windows -> "
        "watermark firing -> keyed stateful alert function) emulated in-process "
        "in Python. No Flink cluster involved."
    )
    wall_ms = (time.perf_counter() - started) * 1000

    _write_outputs(window_stats, alerts)
    report = build_report(mode, mode_detail, meta, window_stats, alerts, episodes, wall_ms)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with RESULTS_FILE.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    print(f"windows   : {meta.get('windows_fired', 0)} fired")
    print(f"alerts    : {len(alerts)} across {len(episodes)} episodes")
    if alert_counts := report["alert_counts"]:
        print(f"by type   : {json.dumps(alert_counts)}")
    print(f"wall time : {report['timings']['wall_time_ms']} ms "
          f"({report['timings']['events_per_sec']} events/s)")
    print(f"report    : {RESULTS_FILE.relative_to(RESULTS_DIR.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
