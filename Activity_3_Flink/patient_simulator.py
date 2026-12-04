"""
Activity 3 - Patient vitals stream simulator (data source for the Flink job).

Produces a continuous vital-signs telemetry stream for 10 monitored patients:
heart rate, blood pressure, SpO2, respiration rate and temperature, with
scripted clinical deterioration episodes so the Flink processor has realistic
anomalies to detect.

    python3 patient_simulator.py --count 12000

Output: results/patient_stream.jsonl  (one JSON event per line)
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parent
RESULTS_DIR = ACTIVITY_DIR / "results"
STREAM_FILE = RESULTS_DIR / "patient_stream.jsonl"

INTERVAL_SECONDS = 5           # one reading per patient every 5 simulated seconds
START_TIME = datetime(2026, 10, 1, 6, 0, 0, tzinfo=timezone.utc)

# patient_id -> (resting HR, resting systolic, resting SpO2, baseline temp)
BASELINES: dict[str, tuple[float, float, float, float]] = {
    "P001": (72, 118, 98, 36.7),
    "P002": (68, 122, 97, 36.6),
    "P003": (80, 115, 98, 36.8),
    "P004": (75, 120, 97, 36.7),
    "P005": (66, 126, 98, 36.5),
    "P006": (78, 117, 97, 36.9),
    "P007": (74, 119, 97, 36.6),
    "P008": (70, 124, 98, 36.7),
    "P009": (76, 121, 97, 36.8),
    "P010": (69, 118, 98, 36.6),
}

# scripted episodes: patient -> (kind, start_minute, end_minute)
EPISODES: dict[str, tuple[str, int, int]] = {
    "P004": ("tachycardia", 25, 55),
    "P007": ("hypoxia", 35, 65),
    "P009": ("hypotension", 50, 80),
    "P011": ("fever", 15, 110),     # P011 not in BASELINES -> ignored, see below
    "P002": ("bradycardia", 70, 95),
    "P006": ("tachycardia", 85, 110),
}
EPISODES.pop("P011", None)          # keep patients = BASELINES keys only


def generate_vitals(count: int = 12000, seed: int = 11):
    """Yield vital-sign events in event-time order (deterministic)."""
    rng = random.Random(seed)
    patients = list(BASELINES)
    n_patients = len(patients)

    for i in range(count):
        patient_id = patients[i % n_patients]
        step = i // n_patients                     # readings round-robin per tick
        ts = START_TIME + timedelta(seconds=step * INTERVAL_SECONDS)
        minute = (ts - START_TIME).total_seconds() / 60.0
        hr_base, sbp_base, spo2_base, temp_base = BASELINES[patient_id]

        hr, sbp, spo2, temp = hr_base, sbp_base, spo2_base, temp_base
        resp = 16
        episode = None

        for epid, (kind, start, end) in EPISODES.items():
            if epid == patient_id and start <= minute <= end:
                episode = kind
                if kind == "tachycardia":
                    hr = rng.uniform(125, 158)
                elif kind == "bradycardia":
                    hr = rng.uniform(40, 49)
                elif kind == "hypoxia":
                    spo2 = rng.uniform(82, 89)
                elif kind == "hypotension":
                    sbp = rng.uniform(76, 88)
                elif kind == "fever":
                    temp = rng.uniform(39.2, 40.1)
                break

        dbp = sbp - rng.uniform(35, 55)
        event = {
            "event_id": i + 1,
            "patient_id": patient_id,
            "ward": f"Ward {(ord(patient_id[-1]) % 4) + 1}",
            "ts": ts.isoformat().replace("+00:00", "Z"),
            "epoch": ts.timestamp(),
            "heart_rate": round(max(30.0, hr + rng.gauss(0, 4)), 1),
            "systolic_bp": round(max(60.0, sbp + rng.gauss(0, 5)), 1),
            "diastolic_bp": round(max(30.0, dbp + rng.gauss(0, 4)), 1),
            "spo2": round(min(100.0, spo2 + rng.gauss(0, 1.2)), 1),
            "resp_rate": round(max(6.0, resp + rng.gauss(0, 2) + (8 if episode == "tachycardia" else 0)), 1),
            "temperature": round(temp + rng.gauss(0, 0.15), 2),
            "episode": episode,
            "device": f"MON-{patient_id}",
        }
        yield event


def write_stream(count: int, seed: int, out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with out_path.open("w", encoding="utf-8") as fh:
        for event in generate_vitals(count, seed):
            fh.write(json.dumps(event) + "\n")
            written += 1
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the patient vitals stream")
    parser.add_argument("--count", type=int, default=12000)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--out", default=str(STREAM_FILE))
    args = parser.parse_args()

    written = write_stream(args.count, args.seed, Path(args.out))
    print(f"[patient_simulator] {written} vitals events -> {args.out}")
    print(f"[patient_simulator] patients={len(BASELINES)} episodes={len(EPISODES)} "
          f"interval={INTERVAL_SECONDS}s")


if __name__ == "__main__":
    main()
