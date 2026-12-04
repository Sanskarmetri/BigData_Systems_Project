# Manual macOS screenshot guide

The submitted project already contains six genuine report images in
`screenshots/`. They were captured from real Terminal and dashboard sessions;
no artificial or staged images are used.

This guide explains how to replace them if you re-run the project and want the
report to show newer output. Screenshots are optional for correctness: the
result JSONs and `evidence/execution_status.json` are the authoritative source
of the published values.

## How to capture (macOS)

1. Bring the relevant Terminal or browser window to the front.
2. Press **⌘ Shift 4**, then **Space** (the pointer becomes a camera).
3. Click the window, then press **Enter**.
4. Move the saved file into `screenshots/` and rename it exactly as below.
   Alternatively use `screencapture -w -t png <path>` from a Terminal that has
   Screen Recording permission.

If output has scrolled off, resize the Terminal window larger, or re-run the
command (see `DEMO_COMMANDS.md`) and capture the final screen.

## Report images

| # | Filename | What should be visible | How to reproduce |
|---|---|---|---|
| 1 | `screenshots/01_Hive.png` | Hive activity output: `MODE: SIMULATED`, queries executed, result rows, failures | `./run_activity.sh 1` |
| 2 | `screenshots/02_Kafka.png` | `MODE: REAL_KAFKA @ localhost:9092`, produced/consumed counts, windows, incidents | `./run_activity.sh 2` |
| 3 | `screenshots/03_Flink.png` | Flink activity output: windows fired, alert and episode summary | `./run_activity.sh 3` |
| 4 | `screenshots/04_MongoDB.png` | `MODE: REAL_MONGODB`, insert/update/delete/index/aggregation summary | `./run_activity.sh 4` |
| 5 | `screenshots/05_Cloud_Analytics.png` | Cloud activity output: `MODE: SIMULATED`, log count, intermediate pairs, anomaly | `./run_activity.sh 5` |
| 6 | `screenshots/06_Dashboard.png` | Browser at `http://127.0.0.1:5173` showing the overview and activity pages | Start backend + frontend from `DEMO_COMMANDS.md` |

## Dashboard preview images

The README uses a second set of genuine dashboard captures:

```text
screenshots/01_overview.png
screenshots/02_activity1_hive_sales.png
screenshots/03_activity2_kafka_traffic.png
screenshots/04_activity3_flink_patients.png
screenshots/05_activity4_mongodb_records.png
screenshots/06_activity5_cloud_analytics.png
```

Replace them in the same way if the dashboard layout changes.

## After capturing

```bash
cd ~/Documents/BigData_Systems_Project
source .venv/bin/activate
python documentation/build_final_report.py
python documentation/build_final_pdf.py
# -> documentation/Big_Data_Systems_Final_Report.docx
# -> documentation/Big_Data_Systems_Final_Report.pdf
```

The builder embeds any PNG that exists and reports missing files. It never
fabricates an image or a value.
