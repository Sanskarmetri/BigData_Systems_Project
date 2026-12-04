"""
Activity 2 - Traffic event simulator (data source for the Kafka pipeline).

Generates a realistic vehicle-telemetry stream: one JSON event per row with
speed, congestion level, weather and occasional incidents.

    python3 traffic_simulator.py --count 2000 --out results/source_stream.jsonl

The producer.py imports `generate_events()`; this file can also be run alone
to inspect the raw stream that would be published to the topic.
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parent
RESULTS_DIR = ACTIVITY_DIR / "results"

# 10 road segments with different base speeds (km/h)
SEGMENTS: dict[str, float] = {
    "M1-North": 95.0,
    "M1-South": 95.0,
    "A40-East": 70.0,
    "A40-West": 70.0,
    "R7-North": 60.0,
    "R7-South": 60.0,
    "B2-Inbound": 50.0,
    "B2-Outbound": 50.0,
    "M6-North": 105.0,
    "M6-South": 105.0,
}
WEATHER = ["clear", "clear", "clear", "rain", "fog", "snow"]
START_TIME = datetime(2026, 10, 1, 8, 0, 0, tzinfo=timezone.utc)
INTERVAL_SECONDS = 3  # one event every 3 simulated seconds


def classify_congestion(speed_kmh: float) -> str:
    if speed_kmh < 25:
        return "heavy"
    if speed_kmh < 50:
        return "moderate"
    return "free"


def generate_events(count: int = 2000, seed: int = 7):
    """Yield `count` traffic events ordered by time (deterministic)."""
    rng = random.Random(seed)
    segments = list(SEGMENTS)
    for i in range(count):
        ts = START_TIME + timedelta(seconds=i * INTERVAL_SECONDS)
        segment = segments[i % len(segments)]
        hour_fraction = (ts - START_TIME).total_seconds() / 3600.0

        # morning rush: speeds sag then recover over ~1.5 h
        rush = 1.0 - 0.35 * max(0.0, 1.0 - abs(hour_fraction - 0.75) / 0.75)
        incident = rng.random() < 0.015
        weather = rng.choice(WEATHER)
        weather_penalty = {"clear": 1.0, "rain": 0.9, "fog": 0.8, "snow": 0.65}[weather]

        speed = SEGMENTS[segment] * rush * weather_penalty + rng.gauss(0, 6)
        if incident:
            speed *= rng.uniform(0.15, 0.45)   # crash / blockage -> sharp drop
        speed = max(0.0, round(speed, 1))

        yield {
            "event_id": i + 1,
            "ts": ts.isoformat().replace("+00:00", "Z"),
            "epoch": ts.timestamp(),
            "road_segment": segment,
            "vehicle_id": f"VEH{rng.randint(1, 800):04d}",
            "direction": "north" if segment.endswith("North") else
                         ("south" if segment.endswith("South") else "east"),
            "speed_kmh": speed,
            "congestion": classify_congestion(speed),
            "weather": weather,
            "incident": incident,
            "lane": rng.randint(1, 4),
            "source": "roadside-loop-detector",
        }


def write_source_stream(count: int, seed: int, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        for event in generate_events(count, seed):
            fh.write(json.dumps(event) + "\n")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the traffic event stream")
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", default=str(RESULTS_DIR / "source_stream.jsonl"))
    args = parser.parse_args()

    path = write_source_stream(args.count, args.seed, Path(args.out))
    print(f"[traffic_simulator] {args.count} events -> {path}")
    with path.open("r", encoding="utf-8") as fh:
        first = json.loads(fh.readline())
    print(f"[traffic_simulator] first event: segment={first['road_segment']} "
          f"speed={first['speed_kmh']} congestion={first['congestion']}")


if __name__ == "__main__":
    main()
