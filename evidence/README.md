# Evidence

This directory preserves genuine execution evidence for the five activities.
Every file here was produced by running the project; nothing is a hand-written
transcript or a fabricated screenshot.

The authoritative summary is
[`execution_status.json`](execution_status.json), updated by the one-command
runner.

---

## 1. What is published

| Path | Contents |
|---|---|
| `execution_status.json` | Latest mode, status, metrics, check counts and run ID for all five activities |
| `execution_runs/` | Selected timestamped run directories (one successful run per activity) |
| `latest/` | Relative symlinks to the selected run directory for each activity |
| `terminal_transcripts/` | Terminal transcripts for the selected runs |
| `dashboard_activity*.png`, `dashboard_complete.png` | Genuine dashboard captures used as supporting evidence |
| `README.md` | This guide |

Older run directories and duplicate transcripts remain on disk for local
provenance but are intentionally excluded from Git. See
[`../documentation/project_audit.md`](../documentation/project_audit.md).

---

## 2. Selected runs

| Activity | Run ID | Run directory |
|---|---|---|
| 1 — Hive | `20261202_123235_32680` | `execution_runs/20261202_123235_32680/Activity_1_Hive/` |
| 2 — Kafka | `20261202_122958_32619` | `execution_runs/20261202_122958_32619/Activity_2_Kafka/` |
| 3 — Flink | `20261202_122014_32320` | `execution_runs/20261202_122014_32320/Activity_3_Flink/` |
| 4 — MongoDB | `20261202_122014_32320` | `execution_runs/20261202_122014_32320/Activity_4_MongoDB/` |
| 5 — Cloud | `20261202_122317_32467` | `execution_runs/20261202_122317_32467/Activity_5_Cloud_Analytics/` |

The `latest/` symlinks resolve to those directories:

```text
latest/Activity_1_Hive            -> ../execution_runs/20261202_123235_32680/Activity_1_Hive
latest/Activity_2_Kafka           -> ../execution_runs/20261202_122958_32619/Activity_2_Kafka
latest/Activity_3_Flink           -> ../execution_runs/20261202_122014_32320/Activity_3_Flink
latest/Activity_4_MongoDB         -> ../execution_runs/20261202_122014_32320/Activity_4_MongoDB
latest/Activity_5_Cloud_Analytics -> ../execution_runs/20261202_122317_32467/Activity_5_Cloud_Analytics
```

> GitHub stores and displays symlinks as symlinks rather than resolving them in
> the web UI. Open the run directory directly if a link does not render.

---

## 3. Run directory layout

```text
execution_runs/<run-id>/<Activity>/
├── execution.log          full terminal transcript
├── results.txt            human-readable validation table and metrics
├── summary.json           machine-readable checks, mode and paths
├── .status                0 = success, 1 = failure
├── .done                  present only on success
├── previous_results/      results from before this run (excluded from Git)
└── screenshots/           Terminal captures when available
```

A batch-level `batch.json` and `batch_summary.txt` may also appear at the run
root when `./run_activity.sh all` was used.

---

## 4. How evidence is produced

```bash
# One activity
./run_activity.sh 1

# All five sequentially, stopping on the first failure
./run_activity.sh all

# Current mode and status of all five activities
./run_activity.sh status
```

The runner:

1. checks dependencies and optionally starts Kafka/MongoDB;
2. regenerates the deterministic dataset;
3. runs the existing activity program unchanged;
4. validates the result against the project benchmark;
5. writes a timestamped run directory;
6. updates `execution_status.json` and the `latest/` symlinks.

A successful run exits `0` and writes `.done`. A failed run exits nonzero,
writes `.status=1`, does **not** write `.done`, and leaves earlier successful
evidence untouched.

---

## 5. How evidence maps to the dashboard and report

- The backend reads each activity's **primary result JSON** from its
  `Activity_*/results/` directory, not from `evidence/`.
- `evidence/` is the audit trail that proves the result JSON came from a real
  execution with a recorded mode, check count and transcript.
- The report builder reads the same result JSONs and embeds the screenshots from
  `screenshots/`.
- If you re-run an activity, update the published result JSON and the selected
  evidence run together so the report, README and dashboard remain consistent.

---

## 6. Integrity notes

- `execution.log` files are the raw terminal transcripts; they are re-included
  in Git despite the global `*.log` ignore rule because they are deliverables.
- `previous_results/` is excluded because it duplicates the immediately preceding
  run.
- Screenshots inside run directories were captured automatically when the runner
  was launched from an interactive macOS Terminal with Screen Recording
  permission. When capture is unavailable, the run says so and still succeeds.
- The dashboard images at the top level of this directory are supporting
  captures; the per-run terminal captures are the primary evidence.
- No AWS, Azure, GCP, Hadoop or real Flink cluster evidence exists because those
  services were never claimed or used.
