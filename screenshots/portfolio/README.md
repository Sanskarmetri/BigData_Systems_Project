# Portfolio dashboard captures

These six WebP images are genuine captures of the redesigned dashboard served
locally by FastAPI, using the stored evidence from the 2 December 2026 run.

| File | Page |
|---|---|
| `01_overview.webp` | Pipeline overview |
| `02_activity1_hive_sales.webp` | Hive sales analysis |
| `03_activity2_kafka_traffic.webp` | Kafka traffic stream |
| `04_activity3_flink_patients.webp` | Flink patient monitoring |
| `05_activity4_mongodb_records.webp` | MongoDB product catalogue |
| `06_activity5_cloud_analytics.webp` | Cloud log analytics |

Regenerate after a UI change:

```bash
# From the repository root, with the API serving the built frontend
SCREENSHOT_DIR=screenshots/portfolio \
SCREENSHOT_FORMAT=webp \
node scripts/screenshot_dashboard.mjs http://127.0.0.1:8000
```

The original submitted report captures (`01_Hive.png` … `06_Dashboard.png`) and
the earlier dashboard preview images remain in the parent `screenshots/`
directory and are not overwritten by this command.

See the [manual screenshot guide](../../documentation/MANUAL_SCREENSHOT_GUIDE.md)
and the [screenshot manifest](../../documentation/SCREENSHOT_CAPTURE_MANIFEST.md).
