# Troubleshooting

Common failures, what they mean, and the shortest safe fix. Run commands from
the repository root with the virtual environment active unless stated otherwise.

---

## Quick diagnosis

```bash
# 1. Is the API alive?
curl -s http://127.0.0.1:8000/api/health

# 2. Does the API see all five result files?
curl -s http://127.0.0.1:8000/api/overview | python -m json.tool

# 3. Do the tests pass?
python -m pytest tests/ -q

# 4. Does the frontend build?
cd frontend && npm run build && cd ..

# 5. Are the Compose services healthy?
docker compose ps
```

---

## 1. `ModuleNotFoundError` when starting the backend

**Symptom**

```text
ModuleNotFoundError: No module named 'fastapi'
```

**Cause:** the virtual environment is not active, or dependencies were
installed into a different interpreter.

**Fix**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
which python
```

`which python` should point inside `.venv`.

If you only need the API:

```bash
python -m pip install -r backend/requirements.txt
```

---

## 2. Port 8000 or 5173 already in use

**Symptom**

```text
[Errno 48] Address already in use
```

**Fix (macOS/Linux)**

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
lsof -nP -iTCP:5173 -sTCP:LISTEN
kill <PID>
```

Or use a different port:

```bash
API_PORT=8010 python -m uvicorn backend.main:app --port 8010
cd frontend && npm run dev -- --port 5174
```

If you change the backend port, update the Vite proxy in
[`frontend/vite.config.js`](../frontend/vite.config.js) or set
`VITE_API_BASE_URL`.

---

## 3. Dashboard says “API unavailable”

**Cause:** FastAPI is not running, is on another port, or the frontend build
points at the wrong base URL.

**Check**

```bash
curl -i http://127.0.0.1:8000/api/health
```

**Fix**

```bash
source .venv/bin/activate
API_HOST=127.0.0.1 API_PORT=8000 python -m uvicorn backend.main:app \
  --reload --host 127.0.0.1 --port 8000
```

In development, the Vite proxy expects `127.0.0.1:8000`. In a production build,
`VITE_API_BASE_URL` must include `/api`.

---

## 4. A page shows “This activity has not been run yet”

This is **not** a dashboard bug. The result file is missing.

**Fix**

```bash
./run_activity.sh 1       # or 2, 3, 4, 5
./run_activity.sh status
```

For Kafka and MongoDB, start the services first:

```bash
docker compose up -d kafka mongo
docker compose ps
```

The API intentionally returns `not_run` rather than an empty success response.
See [api.md](api.md#missing-results).

---

## 5. Kafka activity fails or falls back

**Symptom:** Activity 2 reports that the broker is unreachable, or the consumer
times out.

**Check**

```bash
docker compose ps
docker compose logs --tail=80 kafka
```

The broker is healthy when `bdp-kafka` shows `Up (healthy)`.

**Fix**

```bash
docker compose up -d kafka
# wait for healthy, then
./run_activity.sh 2
```

If the topic is stale:

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 --list
```

Do not delete evidence to “fix” a failed run. Re-run the activity; the runner
preserves previous successful evidence.

---

## 6. MongoDB activity fails or records `SIMULATED`

**Check**

```bash
docker compose ps
docker compose logs --tail=80 mongo
```

**Fix**

```bash
docker compose up -d mongo
./run_activity.sh 4
```

A local MongoDB on `127.0.0.1:27017` also works. Override the connection string
in `.env` if needed:

```dotenv
MONGO_URI=mongodb://localhost:27017
USE_REAL_SERVICES=true
```

The `SIMULATED` label is required when the `mongomock` fallback is used. Do not
change it to look real.

---

## 7. Frontend CORS error after deployment

**Symptom**

```text
Access to XMLHttpRequest at 'https://api...' from origin 'https://app...'
has been blocked by CORS policy
```

**Cause:** the backend allow-list does not contain the exact frontend origin.

**Fix**

Set the backend environment variable to the origin without a trailing slash:

```dotenv
CORS_ORIGINS=https://your-frontend.vercel.app
```

Redeploy or restart the API, then reload the frontend. Multiple origins are
comma-separated. Do not use `*` as a shortcut.

See [deployment.md](deployment.md#8-cors-checklist).

---

## 8. `npm install` or `npm ci` fails

**Check versions**

```bash
node --version
npm --version
```

Use Node 18+ (the CI workflow uses Node 20). Then:

```bash
cd frontend
rm -rf node_modules
npm ci
```

If `package-lock.json` is out of sync, run `npm install` once and commit the
updated lockfile. Do not delete the lockfile from Git.

**Permission errors on macOS:** avoid `sudo npm`. Fix ownership of the project
folder or use a Node version manager such as `nvm`.

---

## 9. Frontend build warns about a large chunk

The chart library is intentionally split into a separate `charts` chunk. A
warning about a chunk above 500 KB can appear on some builds; the current Vite
configuration splits React and Recharts, and the build still succeeds.

If the warning becomes an actual performance problem, lazy-load activity routes
and chart components. See [performance.md](performance.md#3-frontend-build).

---

## 10. `docker compose config` fails in CI

**Check locally**

```bash
docker compose config --quiet
```

Common causes:

- Docker Compose v1 (`docker-compose`) instead of the v2 plugin;
- an unset environment variable referenced by the file;
- invalid YAML indentation.

The project uses the v2 command `docker compose`. Install a current Docker
Desktop or the Compose plugin.

---

## 11. Tests fail after editing activity code

```bash
python -m pytest tests/ -q
```

The suite checks result artefacts, benchmark counts, API behaviour and mode
disclosure. If you intentionally changed a result, update the corresponding
documentation and report **after** confirming the new run is genuine. Do not
weaken a test merely to make it pass.

A single deprecation warning from Starlette's test client is expected on the
current dependency set.

---

## 12. Markdown links or the secret scan fail

Run the same checks used by CI:

```bash
python scripts/ci/check_repository.py
python scripts/ci/check_markdown_links.py
python scripts/ci/check_secrets.py
```

**Link failure:** a referenced file was renamed. Fix the link; do not delete the
target just to silence the check.

**Secret finding:** remove the credential from the working tree and rotate it if
it was ever real. Never commit a real token, even temporarily. `.env.example`
must contain placeholders only.

---

## 13. Report regeneration fails

```bash
source .venv/bin/activate
python documentation/build_final_report.py
python documentation/build_final_pdf.py
```

- The builder needs the five result JSON files.
- It embeds screenshots from `screenshots/`; missing files are skipped with a
  message.
- The PDF step needs the local conversion toolchain documented in
  [build_final_pdf.py](../documentation/build_final_pdf.py) and
  [MANUAL_SCREENSHOT_GUIDE.md](MANUAL_SCREENSHOT_GUIDE.md).

Do not overwrite the submitted final report unless you intentionally regenerate
it from verified results.

---

## 14. Everything looks stale

The dashboard reads files at request time. There is no long-lived cache.

```bash
# Confirm the API sees the new data
curl -s http://127.0.0.1:8000/api/overview | python -m json.tool

# Hard-refresh the browser
# macOS Chrome: Cmd+Shift+R
```

If the API returns new data but the browser does not, check the Network tab for
a cached request or a service worker. This project does not register one, so a
hard refresh normally resolves it.

---

## 15. Getting help

Collect this information before opening an issue:

```bash
python --version
node --version
docker compose version
python -m pytest tests/ -q
curl -s http://127.0.0.1:8000/api/health
```

Include the failing command, the exact error, and whether the run was against a
real service or a simulation. Never paste `.env` contents or credentials.
