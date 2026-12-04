# Activity 2 — Kafka Traffic Stream

## Objective

Build a decoupled **producer → topic → consumer** streaming pipeline for
vehicle-telemetry events and perform windowed aggregation on the consumer side.

## Files

| Path | Purpose |
|------|---------|
| `traffic_simulator.py` | Data source: 10 road segments, weather, incidents (also a CLI) |
| `producer.py` | Publishes events to Kafka (or the local file-broker fallback) |
| `consumer.py` | Consumes the topic, aggregates windows/segments, writes results |
| `results/stream_results.json` | Full run report (mode, broker, windows, segments) |
| `results/topic_traffic_events.jsonl` | Dump of every consumed message |
| `results/window_aggregates.csv` | 60-second tumbling windows |
| `results/segment_stats.csv` | Per-road-segment statistics |
| `results/producer_stats.json` | Producer throughput/timings |
| `results/broker/traffic_events.jsonl` | Simulated-broker segment (sim mode only) |

## Execution mode (honest disclosure)

Mode is **auto-detected at run time** and recorded in `stream_results.json`:

* **`REAL_KAFKA`** — a broker answers at `KAFKA_BOOTSTRAP_SERVERS`
  (default `localhost:9092`) **and** the `kafka-python` client is installed.
  Start the broker with Docker:

  ```bash
  docker compose up -d kafka
  .venv/bin/pip install kafka-python
  ```

* **`SIMULATED`** — otherwise. Events are appended to a local JSONL file that
  mimics an append-only topic segment (with an `END` sentinel). This is a
  **local emulation, not a distributed broker**, and the result file says so.

Force a mode with `--real` / `--sim`. A real run also records broker metadata
from `KafkaAdminClient.describe_cluster()` as evidence. If the broker answers
but no records are consumed, the consumer exits with an error instead of
silently writing an empty result; the incident list is never capped.

## Run it

```bash
cd Activity_2_Kafka
# terminal A (consumer waits for the producer's END sentinel):
../.venv/bin/python consumer.py
# terminal B:
../.venv/bin/python producer.py --count 2000

# or sequentially:
../.venv/bin/python producer.py --count 2000 && ../.venv/bin/python consumer.py
```

## Pipeline

```
traffic_simulator.generate_events()      # event-time ordered JSON records
        │  2 000 events, 3 s apart, 2026-10-01 08:00 UTC+
        ▼
producer.py  ──►  topic "traffic_events"   (REAL broker | simulated segment)
        ▼
consumer.py                              # separate process, no shared state
        ├─ tumbling 60 s windows (avg/min speed, congestion, incidents)
        ├─ keyed per-segment statistics (congestion ratio)
        └─ incident detection (sharp speed drops)
        ▼
results/stream_results.json (+ CSVs)
```

Key consumer metrics: windowed average/min speed, heavy-congestion counts,
per-segment congestion ratio, incident list, producer/consumer throughput.
