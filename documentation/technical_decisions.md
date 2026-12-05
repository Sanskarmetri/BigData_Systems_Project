# Technical Decisions

Short architecture decision records for choices that shape the repository. The
goal is to make trade-offs visible, not to claim that every choice is optimal.

---

## ADR-01 — Keep the top-level `Activity_*` layout

**Decision:** activities stay in `Activity_1_Hive` through
`Activity_5_Cloud_Analytics` at the repository root.

**Why:** the runner, backend path resolution, evidence layout, screenshots and
report builder already depend on these paths. Moving them into `activities/`
would create churn without improving the submitted demo.

**Consequence:** the repository root is busier than a typical application. This
is documented explicitly in the README and architecture so reviewers are not
surprised.

---

## ADR-02 — Results-as-files contract

**Decision:** each activity writes a self-describing JSON report plus optional
CSV artefacts. FastAPI reads those files; it never recomputes an activity.

**Why:**

- the dashboard remains a truthful presentation of an actual run;
- activities can be developed and executed independently;
- missing data produces an explicit `not_run` response;
- evidence can be inspected without starting the API.

**Consequence:** the dashboard is not a job scheduler. Users run activities from
the command line. Hosted deployments serve committed results only.

---

## ADR-03 — Real services where possible, simulations where honest

**Decision:** use a real Docker Kafka broker and a real MongoDB server for
Activities 2 and 4; simulate Hive, Flink and Hadoop MapReduce programming models
where a real cluster is not part of the submitted environment.

**Why:** the submission demonstrates understanding of all five paradigms without
pretending that a laptop runs a production cluster. A real broker and a real
document database add genuine operational evidence; a fake cluster claim would
not.

**Consequence:** every result carries `mode` and `mode_detail`. The UI surfaces
both. Kafka and MongoDB are single-node, unauthenticated local services and are
described as such.

---

## ADR-04 — DuckDB as the HiveQL execution layer

**Decision:** parse authentic HiveQL and translate it to SQL executed by
embedded DuckDB.

**Why:** it exercises real analytical SQL, external-table semantics and window
functions without a Hadoop/Hive installation. It is fast and reproducible on a
student laptop.

**Consequence:** it is labelled `SIMULATED`. HiveServer2 behaviour, Tez plans and
distributed execution are out of scope. The `--real` path exists but is not part
of the submitted evidence.

---

## ADR-05 — In-process Flink semantics

**Decision:** implement `keyBy`, event-time tumbling windows, watermarks and
keyed alert state in Python rather than embedding Flink in the default path.

**Why:** it makes the semantics testable and portable. The report can explain the
model without requiring a JVM cluster.

**Consequence:** no checkpointing, network shuffle or state-backend behaviour is
demonstrated. The mode is `SIMULATED`, and real Flink is a separate roadmap
item rather than a hidden replacement.

---

## ADR-06 — Local multiprocessing for MapReduce

**Decision:** use Python worker processes for map, shuffle and reduce.

**Why:** it demonstrates the programming model and produces measurable
intermediate-pair counts without the operational weight of Hadoop/YARN.

**Consequence:** it is not a distributed benchmark. The 105,735 intermediate
pairs are genuine for the local implementation, and the UI labels the activity
`SIMULATED`.

---

## ADR-07 — FastAPI as a read-only API

**Decision:** expose result documents, summaries, lists and pre-shaped chart
data. Do not expose write or job-trigger endpoints.

**Why:** read-only endpoints are safe to host publicly, require no
authentication, and cannot mutate evidence. The API contract is small enough to
test thoroughly.

**Consequence:** the dashboard cannot start a run. That is a deliberate product
boundary, not an unfinished feature.

---

## ADR-08 — React, Vite and Recharts

**Decision:** keep the existing React 18 + Vite + Recharts stack and redesign the
shell rather than introducing a new framework.

**Why:** the stack already works, builds quickly and keeps the portfolio
easy to review. The improvement should come from information hierarchy,
responsive behaviour, honest states and visual polish — not a rewrite.

**Consequence:** the chart bundle is large. Route-level code splitting is listed
in the roadmap. The current build splits React and Recharts into separate
chunks.

---

## ADR-09 — API metadata for freshness

**Decision:** `/api/overview` returns both `loaded_at` (when the API read the
files) and `data_as_of` (latest activity finish time from
`evidence/execution_status.json`).

**Why:** “generated at page load” is not the same as “results were produced then”.
Conflating them would mislead a viewer.

**Consequence:** if the status file is missing, `data_as_of` is `null` and the UI
shows `Unknown`. It never invents a timestamp.

---

## ADR-10 — CI validates behaviour and integrity, not deployment

**Decision:** GitHub Actions runs pytest, the frontend production build, Compose
validation, Markdown link checks, required-file/result checks and a
high-confidence secret scan.

**Why:** these are deterministic checks that protect the portfolio from broken
links, missing evidence and accidental credential commits. Deployment requires
external accounts and manual authorization.

**Consequence:** CI does not prove that Render or Vercel work. A deployment is
only claimed after the public health endpoint and dashboard are verified.

---

## ADR-11 — Deployment configuration is committed, deployment is not

**Decision:** include `frontend/vercel.json`, `render.yaml`, a backend Dockerfile
and environment templates, but do not deploy or commit credentials.

**Why:** it shows deployment readiness and gives the owner a safe path to run the
demo manually. It avoids inventing URLs, tokens or a “live” badge that cannot be
verified.

**Consequence:** the README labels deployment as prepared, not live. Public URLs
must be added only after a real verification step.

---

## ADR-12 — Preserve submitted evidence

**Decision:** do not overwrite the final report, delete older evidence runs or
replace genuine terminal screenshots during portfolio work.

**Why:** the project's credibility depends on traceability. A polished README is
worth less than an auditable run.

**Consequence:** new dashboard screenshots live in `screenshots/portfolio/`, while
the submitted report and its referenced captures remain in place.
