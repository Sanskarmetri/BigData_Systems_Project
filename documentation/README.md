# Documentation

This directory contains the written deliverables for the Big Data Systems
project. Start with the project overview, then use the architecture and activity
details for depth.

| Document | What it covers |
|---|---|
| [Project overview](project_overview.md) | Introduction, problem statement, objectives, scope, deliverables and success criteria |
| [Architecture](architecture.md) | High-level architecture, data flow, per-activity execution models, backend, frontend and evidence pipeline |
| [Activity details](activity_details.md) | What/why/problem/architecture/implementation/dataset/steps/commands/results/screenshots/limitations/conclusion for all five activities |
| [Results](results.md) | Verified metrics, run IDs, evidence paths and validation output |
| [API reference](api.md) | Endpoint catalogue, response conventions, missing-result behaviour and CORS |
| [Setup guide](setup_guide.md) | Fresh-clone setup on macOS/Linux, Docker services, backend, frontend and troubleshooting |
| [Execution guide](execution_guide.md) | One-command runner, direct activity commands, expected output and evidence layout |
| [Deployment guide](deployment.md) | Vercel + Render preparation, environment variables, health checks and rollback |
| [Performance notes](performance.md) | Measured activity timings, API sizes, frontend bundle and interpretation limits |
| [Troubleshooting](troubleshooting.md) | Symptom → cause → fix for setup, services, API, frontend, CI and reporting |
| [Roadmap](roadmap.md) | Separately scoped real Hive, Flink, Hadoop MapReduce, multi-broker Kafka and MongoDB replica-set work |
| [Technical decisions](technical_decisions.md) | ADR-style record of the architecture, honesty and deployment trade-offs |
| [Project audit](project_audit.md) | Audit checklist, exclusions, secret scan, known limitations and packaging decisions |
| [References](References.md) | Literature and official documentation used by the project |
| [Screenshot capture manifest](SCREENSHOT_CAPTURE_MANIFEST.md) | Inventory and provenance of the genuine screenshots |
| [Manual screenshot guide](MANUAL_SCREENSHOT_GUIDE.md) | How to capture replacement Terminal/dashboard screenshots on macOS |

## Generated report

| File | Description |
|---|---|
| [Big_Data_Systems_Final_Report.pdf](Big_Data_Systems_Final_Report.pdf) | Complete final report (PDF) |
| [Big_Data_Systems_Final_Report.docx](Big_Data_Systems_Final_Report.docx) | Editable final report (DOCX) |

Rebuild the report after re-running activities or changing screenshots:

```bash
source .venv/bin/activate
python documentation/build_final_report.py
python documentation/build_final_pdf.py
```

## Report builder source

| File | Description |
|---|---|
| `build_final_report.py` | Reads the five result JSONs and generates the DOCX report |
| `build_final_pdf.py` | Converts the generated DOCX to a matching PDF |
| `archive/` | Superseded report sources, kept locally and excluded from Git |
