# Project Audit

This audit records what was inspected, what was verified, what was intentionally
excluded from version control, and what remains as a known limitation. It was
performed before the initial public commit so the repository is understandable,
reproducible and free of credentials.

**Audit snapshot:** 4 December 2026  
**Project root:** `~/Documents/BigData_Systems_Project`  
**Branch:** `main`  
**Remote:** [`github.com/Sanskarmetri/BigData_Systems_Project`](https://github.com/Sanskarmetri/BigData_Systems_Project)

---

## 1. Scope

The audit covered:

- all five activity directories and their source, data and result artefacts;
- the FastAPI backend and React frontend;
- the Docker Compose services;
- the one-command activity runner and evidence pipeline;
- the automated test suite;
- documentation, screenshots and the generated report;
- repository hygiene, secrets and large/legacy files.

Working source code and original datasets were preserved. No activity logic was
rewritten for presentation purposes.

---

## 2. Verification checklist

| Check | Result | Evidence |
|---|---|---|
| All five activity directories present | **PASS** | `Activity_1_Hive` … `Activity_5_Cloud_Analytics` |
| All five primary result JSONs present | **PASS** | Each activity's `results/` directory |
| Result values match the documented benchmarks | **PASS** | [`results.md`](results.md), [`execution_status.json`](../evidence/execution_status.json) |
| Automated tests | **PASS** — 30 passed, 1 warning | `.venv/bin/python -m pytest tests/ -q` |
| Docker Compose configuration | **PASS** | `docker compose config` exit code 0 |
| Frontend production build | **PASS** — 729 modules transformed | `npm run build` |
| Backend API tests | **PASS** | `tests/test_api.py` via FastAPI TestClient |
| Mode disclosure on every activity | **PASS** | Result JSON `mode` / `mode_detail`, dashboard badge |
| No `.env` file committed | **PASS** | Only `.env.example` exists; `.env` is git-ignored |
| No obvious credentials in source/docs | **PASS** | Secret scan over source, config and documentation |
| README images and relative links | **PASS** | `scripts/ci/check_markdown_links.py` |
| GitHub Actions CI | **PASS locally** | `.github/workflows/ci.yml`; first hosted run occurs after the branch is pushed |
| Deployment configuration | **PREPARED, NOT DEPLOYED** | `frontend/vercel.json`, `render.yaml`, `backend/Dockerfile` |
| Final report regenerated from current JSON | **PASS** | `documentation/Big_Data_Systems_Final_Report.docx` / `.pdf` |
| Git remote / push | **PASS** | `origin` configured; `main` tracks `origin/main` |

---

## 3. Actual results confirmed

The audit re-read the result JSON files rather than relying on old prose.

| Activity | Confirmed headline |
|---|---|
| Hive | 9 queries, 90 result rows, 0 failures, 11.942 ms |
| Kafka | 2,000 produced / 2,000 consumed, 100 windows, 34 incidents, cluster `5L6g3nShT-eMCtK--X86sw` |
| Flink | 12,000 events, 1,000 windows, 179 alerts, 8 episodes |
| MongoDB | 300 inserted, 301 live after upsert, 4 indexes, 4 aggregations, MongoDB 7.0.45 |
| Cloud | 10,000 logs, 105,735 intermediate pairs, 1 anomaly `203.0.113.66` |

A previous report draft contained stale MongoDB and Kafka values. The report was
regenerated from the current JSON artefacts so the published report matches the
evidence.

---

## 4. Intentionally excluded from Git

These items remain on disk for provenance but are not part of the public
repository. None of them is required to build, run or understand the project.

| Excluded path / pattern | Reason |
|---|---|
| `CI52_Self_Learning_Report_1MS24CI139.docx` | Unrelated self-learning report (22 MB) |
| `redesigned_report/` | Historical report redesign workspace |
| `latex/`, `chapters/`, `preamble/`, `figures/`, `backup_before_redesign/` | Legacy LaTeX/report sources superseded by `documentation/` |
| `Final_Reports/` | Historical report exports |
| `report.pdf`, `report.tex`, `report.aux`, `report.log`, `report.lof`, `report.lot`, `report.out`, `report.toc`, `references.aux`, `references.tex`, `rit_header.png` | Root-level LaTeX build artefacts |
| `documentation/archive/` | Superseded report builder and old Markdown/DOCX |
| `evidence/demo_execution/` | Historical demo evidence, not the authoritative runner |
| Older `evidence/execution_runs/<run-id>/` directories | Duplicate runs; latest successful run per activity is published |
| Older `evidence/terminal_transcripts/*.txt` | Duplicate transcripts; latest run per activity is published |
| `evidence/execution_runs/20261202_122014_32320/Activity_1_Hive/` | Earlier Hive run; newer Hive evidence is published |
| `evidence/execution_runs/20261202_122014_32320/Activity_2_Kafka/` | Earlier Kafka run; newer Kafka evidence is published |
| `evidence/execution_runs/20261202_122014_32320/Activity_5_Cloud_Analytics/` | Earlier Cloud run; newer Cloud evidence is published |
| `evidence/execution_runs/**/previous_results/` | Duplicated pre-run backups |
| `evidence/backend.log` | Local server log, not a deliverable |
| `.venv/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `frontend/dist/` | Generated dependencies/build output |
| `.env`, `.env.*` (except `.env.example`) | Local secrets/configuration |
| `.DS_Store`, `*.textClipping`, editor folders | OS/editor noise |

The selected run directories are:

```text
20261202_123235_32680   Activity 1 — Hive
20261202_122958_32619   Activity 2 — Kafka
20261202_122014_32320   Activities 3 and 4 — Flink and MongoDB
20261202_122317_32467   Activity 5 — Cloud analytics
```

---

## 5. Secrets and configuration

- No `.env` file was found in the project root.
- `.env.example` contains only local defaults (`127.0.0.1`, `localhost:9092`,
  `mongodb://localhost:27017`); it has no credentials.
- The Docker services use no authentication in the local demonstration by
  design. This is documented as a limitation, not presented as production-ready.
- A scan for common secret patterns (`api_key`, `secret`, `password`, `token`,
  AWS keys, private-key headers) found only library/variable names and no
  committed credentials.
- The frontend `dist/` bundle is generated and excluded from Git.

---

## 6. Documentation and consistency

The following documentation was written or refreshed for the public repository:

| Document | Purpose |
|---|---|
| `README.md` | Portfolio landing page: student details, activities, architecture, results, setup, limitations |
| `documentation/project_overview.md` | Problem statement, objectives, scope, deliverables |
| `documentation/architecture.md` | System architecture with Mermaid diagrams |
| `documentation/activity_details.md` | Detailed five-activity documentation |
| `documentation/results.md` | Verified metrics, run IDs and evidence paths |
| `documentation/setup_guide.md` | Fresh-clone setup and troubleshooting |
| `documentation/execution_guide.md` | Execution workflow and expected output |
| `documentation/project_audit.md` | This audit |
| `documentation/README.md` | Documentation index |
| `datasets/README.md` | Dataset catalogue |
| `evidence/README.md` | Evidence structure and selected runs |

Screenshots were renamed where an accidental leading space in the filename
would break Markdown links. The report builder was updated to use the cleaned
paths.

---

## 7. Known limitations

1. **Single workstation.** All activities run on one macOS laptop. No multi-node
   or cloud deployment is claimed.
2. **Two real services only.** Kafka and MongoDB run as single-node Docker
   containers. Hive, Flink and MapReduce are labelled simulations.
3. **Synthetic data.** Datasets are deterministic and generated locally; the
   suspicious IP in Activity 5 is part of the generated dataset.
4. **Timing variability.** Wall times and throughput vary slightly between
   machines. Correctness counts and headline metrics are stable.
5. **Symlinked latest evidence.** `evidence/latest/<Activity>` uses relative
   symlinks. GitHub stores and displays them as symlinks; the actual files are
   available in the referenced run directory.
6. **Optional profiles unused.** The `bigdata` Docker profile (Flink/Trino) is
   included for completeness but is not used by the submitted runs.
7. **Screenshots are run-specific.** Screenshots were captured during genuine
   executions, but their visible metrics may correspond to an earlier run than
   the latest JSON. The JSON artefacts and `execution_status.json` are the
   authoritative source for the published values.

---

## 8. Packaging decision

The repository publishes:

- all activity source code and deterministic dataset generators;
- the committed datasets needed to reproduce the documented results;
- the latest successful evidence run for each activity;
- the genuine screenshots used by the README and report;
- the backend, frontend, tests and Docker Compose configuration;
- the refreshed documentation and final report.

The repository does **not** publish credentials, local virtual environments,
dependency directories, build output, unrelated coursework, or duplicate
historical evidence. This keeps the public repository focused and reviewable
without discarding the local provenance trail.
