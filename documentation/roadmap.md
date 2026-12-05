# Roadmap

The current repository is complete for its submitted scope: five activities,
stored evidence, a read-only dashboard and an honest real/simulated split.
Everything below is future work and is **not implemented**. It must not be
described as present-tense capability until it is built, run and evidenced.

---

## 1. Guiding rules

1. **Never replace a working simulation silently.** Add a separate real
   implementation beside it and preserve the existing result artefacts.
2. **Every future run must record its mode.** New modes must be explicit, for
   example `REAL_HIVE`, `REAL_FLINK` or `REAL_HADOOP`, and surfaced by the API
   and dashboard.
3. **Evidence first.** A roadmap item is complete only when it has a
   reproducible command, a stored result, a validation check and a documented
   cost/prerequisite.
4. **No downgrade of the current demo.** A machine without Docker or a cluster
   must still be able to run the submitted simulation path.

---

## 2. Status at a glance

| Item | Current state | Target |
|---|---|---|
| Hive / HiveQL | DuckDB translation, `SIMULATED` | Real HiveServer2 execution, separate mode |
| Flink | In-process DataStream semantics, `SIMULATED` | Real Flink cluster job, separate mode |
| MapReduce | Python multiprocessing, `SIMULATED` | Hadoop MapReduce on HDFS/YARN, separate mode |
| Kafka | One broker, real producer/consumer | Multi-broker cluster with replication |
| MongoDB | One server, real CRUD/aggregations | Replica set with failover evidence |
| Hosted demo | Configuration prepared, not deployed | Public Vercel + Render demo after approval |
| Frontend | Read-only dashboard | Route-level code splitting and deeper filters |

---

## 3. Real Hive implementation

**Goal:** execute the existing authentic HiveQL against a real Hive warehouse
without changing the submitted DuckDB path.

### Work

- Add a `hive-real` Compose profile with Hive Metastore, HiveServer2 and a
  compatible execution engine.
- Store the supermarket CSV data in the warehouse `LOCATION` paths referenced
  by the `.hql` file.
- Implement the existing `--real` path with `pyhive` or `beeline`, including
  connection and query timeouts.
- Record `mode = REAL_HIVE`, server version, metastore version and query timings.
- Keep `SIMULATED` for the embedded DuckDB run.

### Acceptance criteria

- The same 9 statements complete against HiveServer2.
- Row counts match the simulation or differences are explained by SQL-engine
  semantics.
- The evidence directory contains the Hive transcript and result JSON.
- The dashboard shows `REAL_HIVE` and does not relabel the existing run.

### Risks

- Hive/Tez/HDFS startup is heavy for a laptop.
- HiveQL dialect differences may require changes that must not be applied to
  the simulation path.
- Container memory and port requirements should be documented before use.

---

## 4. Real Flink implementation

**Goal:** run the patient-vitals job on a real Flink cluster while preserving
the deterministic Python model.

### Work

- Write a PyFlink or Java DataStream job with `keyBy(patient_id)`, event-time
  tumbling windows, watermarks and keyed alert state.
- Add a `flink-real` Compose profile with JobManager, TaskManager and a source
  connector.
- Reuse the existing 12,000-reading generator output as the bounded source.
- Record `mode = REAL_FLINK`, Flink version, job ID, parallelism and checkpoint
  settings.
- Keep the existing simulations available for machines without Flink.

### Acceptance criteria

- The job reaches `FINISHED` and produces the same alert counts, or documented
  differences.
- Event-time windows close correctly when the watermark advances.
- Evidence includes the Flink job ID, logs and result JSON.
- The API and dashboard expose the new mode without changing old result files.

### Risks

- PyFlink packaging and JVM/Python version compatibility.
- Window semantics differ subtly between the model and Flink; correctness must
  be checked, not assumed.
- Checkpointing and state backend configuration add operational complexity.

---

## 5. Real Hadoop MapReduce implementation

**Goal:** implement the log-analysis workload with Hadoop MapReduce, HDFS and
YARN rather than local multiprocessing.

### Work

- Move the 10,000-line access log into HDFS.
- Implement mapper and reducer classes (Java or Hadoop Streaming).
- Run the job on a local Hadoop pseudo-distributed cluster first.
- Record `mode = REAL_HADOOP`, HDFS paths, job ID, mapper/reducer counts and
  counters.
- Preserve the existing Python MapReduce result and its 105,735 intermediate
  pairs as the simulation baseline.

### Acceptance criteria

- The job completes on YARN and writes output to HDFS.
- Error counts, top pages and suspicious-IP detection match the simulation or
  differences are explained.
- The evidence contains the `hadoop jar`/streaming command and job counters.
- The dashboard labels the run `REAL_HADOOP`.

### Risks

- Pseudo-distributed Hadoop is slow and memory-hungry.
- Java tooling may be an extra prerequisite.
- HDFS output directories must be cleaned between runs without deleting
  submitted evidence.

---

## 6. Multi-broker Kafka

**Goal:** demonstrate replication and broker-failure behaviour, not just a
single-node broker.

### Work

- Add a three-broker Kafka cluster (KRaft or ZooKeeper) with a replication
  factor of 3 and `min.insync.replicas=2`.
- Create a topic with multiple partitions.
- Run the existing producer/consumer across the cluster.
- Add a controlled broker-stop exercise and capture consumer recovery.
- Record broker IDs, partition leaders, replicas, ISR and failure timeline.

### Acceptance criteria

- The topic reports replication factor 3 and a healthy ISR.
- Producing and consuming still work after one broker is stopped.
- Evidence documents the failover and any message-retry behaviour.
- The existing single-broker evidence remains untouched.

### Risks

- Laptop CPU/memory limits with three brokers.
- Rebalancing and retry semantics can change counts; expected behaviour must be
  documented rather than hidden.
- Not a production durability claim.

---

## 7. MongoDB replica set

**Goal:** demonstrate replication, elections and read/write behaviour with a
real replica set.

### Work

- Convert the Compose MongoDB service into a three-member replica set with
  keyfile authentication for the demo environment.
- Initialise the set and verify `rs.status()`.
- Run the existing catalogue workload against the primary.
- Stop the primary, observe an election, and repeat a read.
- Record `mode = REAL_MONGODB_REPLICA_SET`, member states and election
  evidence.

### Acceptance criteria

- Three members reach `PRIMARY`/`SECONDARY` states.
- A new primary is elected after the old one stops.
- Reads and writes recover within a documented window.
- The submitted single-node `REAL_MONGODB` result remains as evidence.

### Risks

- Authentication/keyfile setup is easy to misconfigure.
- Election timing is environment-dependent.
- The workload currently assumes a single URI; connection-string and retry
  handling need tests.

---

## 8. Hosted demonstration

The deployment configuration is prepared, but **nothing is deployed**.

Planned sequence after explicit authorization:

1. Deploy the FastAPI service to Render and verify `/api/health`.
2. Set `CORS_ORIGINS` to the Vercel origin.
3. Deploy the Vite frontend to Vercel with `VITE_API_BASE_URL`.
4. Add a real screenshot and public URLs to the README only after verification.
5. Keep hosted infrastructure read-only; do not connect it to Kafka or MongoDB.

See [deployment.md](deployment.md).

---

## 9. Dashboard and developer experience

Future, lower-risk improvements:

- Lazy-load each activity route and chart bundle to reduce the initial payload.
- Add URL-persisted filters (query, severity, segment) for shareable views.
- Add an activity timeline sourced from `evidence/execution_status.json`.
- Add a small screenshot-regression check for the dashboard.
- Add coverage reporting and a dependency-update policy.
- Keep the API read-only; do not add job-trigger endpoints without a separate
  security design.

---

## 10. Definition of done for any roadmap item

A roadmap item may move to “implemented” only when all of the following exist:

- [ ] A separate implementation path that does not overwrite the current one.
- [ ] A reproducible command documented in the execution guide.
- [ ] A genuine result file with an explicit new mode value.
- [ ] A validation check or test for the new result.
- [ ] Evidence of the run, including a transcript and environment details.
- [ ] API and dashboard exposure that preserves old labels.
- [ ] Documentation of prerequisites, costs, limitations and rollback.
- [ ] No fabricated deployment or cluster claim.

Until then, the honest status is **not implemented**.
