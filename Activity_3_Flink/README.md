# Activity 3 — Flink Patient-Vitals Monitoring

## Objective

Process a continuous patient-vitals stream the Flink way: **keyBy → event-time
tumbling windows → watermark-based window firing → stateful keyed alert
function**, producing clinical alerts and per-window statistics.

## Files

| Path | Purpose |
|------|---------|
| `patient_simulator.py` | Data source: 10 patients, 5 s readings, scripted deterioration episodes |
| `flink_processor.py` | Windowed streaming job + clinical alert rules + report writer |
| `results/patient_stream.jsonl` | 12 000 vital-sign events (event-time ordered) |
| `results/flink_results.json` | Full job report (windows, alerts, episodes, throughput) |
| `results/window_stats.csv` | 1 000 closed 60-second windows (12 readings each) |
| `results/alerts.json` / `results/alerts.csv` | Fired alerts |

## Execution mode (honest disclosure)

**Default: `SIMULATED`.** The job mirrors Apache Flink's DataStream semantics
in-process (no cluster):

* event-time tumbling windows of 60 s,
* a **watermark** equal to the maximum observed event time — a window fires
  only when the watermark passes its end, exactly like Flink's window firing,
* **keyed state** per patient (`keyBy(patient_id)`),
* alert rules evaluated on each closed window (a `KeyedProcessFunction`),
* episodes merged from consecutive same-type alerts (stateful tracking).

The optional `--real` PyFlink submission path was incomplete, so it is now
**disabled with an explicit error** instead of producing an empty or misleading
report. Every submitted run uses the simulated mode recorded in
`results/flink_results.json`.

## Run it

```bash
cd Activity_3_Flink
../.venv/bin/python patient_simulator.py --count 12000   # optional (stream present)
../.venv/bin/python flink_processor.py                   # simulated run
```

Expected console tail:

```
windows   : 1000 fired
alerts    : 179 across 8 episodes
```

## Alert rules (evaluated per window)

| Type | Metric | Condition | Critical when |
|------|--------|-----------|---------------|
| tachycardia | avg heart rate | > 120 bpm | ≥ 150 |
| bradycardia | min heart rate | < 50 bpm | ≤ 40 |
| hypoxia | min SpO₂ | < 90 % | ≤ 85 % |
| hypotension | min systolic BP | < 90 mmHg | ≤ 70 |
| hyperthermia | max temperature | ≥ 39.0 °C | ≥ 40.0 |
| tachypnea | max respiration rate | ≥ 24 /min | ≥ 35 |

Scripted episodes (verified by `tests/test_activities.py`): P004 tachycardia,
P007 hypoxia, P009 hypotension, P002 bradycardia, P006 tachycardia — each
detected as a multi-window clinical episode in `results/flink_results.json`.
