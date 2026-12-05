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

The README uses a second set of genuine dashboard captures in
`screenshots/portfolio/`. They are generated from the running dashboard rather
than captured by hand:

```text
screenshots/portfolio/01_overview.webp
screenshots/portfolio/02_activity1_hive_sales.webp
screenshots/portfolio/03_activity2_kafka_traffic.webp
screenshots/portfolio/04_activity3_flink_patients.webp
screenshots/portfolio/05_activity4_mongodb_records.webp
screenshots/portfolio/06_activity5_cloud_analytics.webp
```

Regenerate them after a UI change:

```bash
SCREENSHOT_DIR=screenshots/portfolio \
SCREENSHOT_FORMAT=webp \
node scripts/screenshot_dashboard.mjs http://127.0.0.1:8000
```

`SCREENSHOT_FORMAT=webp` requires `cwebp`; without it the script keeps PNG files.
The submitted report images (`01_Hive.png` … `06_Dashboard.png`) remain separate
and are not overwritten by this command.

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
