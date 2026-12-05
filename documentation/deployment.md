# Deployment Guide

This guide prepares a two-service deployment:

| Layer | Platform | Configuration |
|---|---|---|
| React dashboard | Vercel | [`frontend/vercel.json`](../frontend/vercel.json) |
| FastAPI result API | Render | [`render.yaml`](../render.yaml) |
| API container (alternative) | Any Docker host | [`backend/Dockerfile`](../backend/Dockerfile) |

The deployment is **read-only**. Activities still run locally; hosted
infrastructure only serves the committed result artefacts.

> **Manual authorization required.** No deployment has been performed. Creating
> a Vercel project, a Render service, or connecting a GitHub account requires
> your credentials and approval. Do not paste tokens into the repository.

---

## 1. Architecture

```mermaid
flowchart LR
    U["Browser"] --> V["Vercel<br/>React + Vite"]
    V -->|"HTTPS · /api/*"| R["Render<br/>FastAPI"]
    R --> D["Activity_*/results/*.json<br/>evidence/execution_status.json"]
```

The frontend calls the API with `VITE_API_BASE_URL`. The backend allows only the
origins listed in `CORS_ORIGINS`.

---

## 2. Environment variables

### Vercel (frontend)

| Variable | Example | Required |
|---|---|---|
| `VITE_API_BASE_URL` | `https://bds-api.onrender.com/api` | Yes |

### Render (backend)

| Variable | Example | Required |
|---|---|---|
| `CORS_ORIGINS` | `https://bigdata-systems.vercel.app` | Yes |
| `API_HOST` | `0.0.0.0` | Set by blueprint |
| `USE_REAL_SERVICES` | `false` | Recommended |
| `PYTHON_VERSION` | `3.12.7` | Set by blueprint |

No secrets, database passwords or cloud keys are needed. The API has no write
endpoints and no authentication layer.

---

## 3. Deploy the backend to Render

1. Push the branch or merge the pull request into `main`.
2. In Render, choose **New → Blueprint** and select the repository.
3. Render reads [`render.yaml`](../render.yaml) and proposes the
   `bigdata-systems-api` web service.
4. Set `CORS_ORIGINS` to the Vercel origin once the frontend URL is known.
5. Deploy and verify the health endpoint:

```bash
curl -fsS https://<service>.onrender.com/api/health
```

Expected response includes `"status":"ok"` and
`"service":"bigdata-systems-api"`.

6. Verify stored results:

```bash
curl -fsS https://<service>.onrender.com/api/overview | python -m json.tool
```

The `summary.ready` value should be `5` because the result JSON files are
committed.

### Free-tier notes

- The Render free instance may sleep after inactivity; the first request can be
  slow.
- The service has no persistent volume because it only reads committed files.
- Do not attach Kafka or MongoDB to this service unless you intentionally extend
  the project. Hosted processing is outside the current scope.

---

## 4. Deploy the frontend to Vercel

1. In Vercel, import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Framework preset: **Vite**.
4. Build command: `npm run build`.
5. Output directory: `dist`.
6. Add `VITE_API_BASE_URL` with the Render URL plus `/api`.
7. Deploy.

The included `vercel.json` provides SPA rewrites and baseline security headers.

### Verify

```bash
curl -I https://<frontend>.vercel.app
```

Open the dashboard and confirm:

- the top bar says **API connected**;
- all five activity cards show a mode badge;
- browser dev tools show requests to the Render URL, not localhost.

If the browser reports a CORS error, the backend `CORS_ORIGINS` value does not
match the Vercel origin exactly. Update it and redeploy the backend.

---

## 5. Alternative: container deployment

Build from the repository root so activity results and evidence are included:

```bash
docker build -f backend/Dockerfile -t bigdata-systems-api .
docker run --rm -p 8000:8000 \
  -e CORS_ORIGINS=http://localhost:5173 \
  bigdata-systems-api
```

Then verify:

```bash
curl -fsS http://127.0.0.1:8000/api/health
curl -fsS http://127.0.0.1:8000/api/overview | head
```

The image does not include the frontend build. Keep Vercel for the UI, or copy
`frontend/dist` into the image and set `FRONTEND_DIST` in a custom build.

---

## 6. Production build instructions

```bash
# Backend environment
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# Frontend
cd frontend
npm ci
VITE_API_BASE_URL=https://<service>.onrender.com/api npm run build
```

The build output is `frontend/dist/`. It contains hashed assets and the SPA
entry point.

To let FastAPI serve that build locally:

```bash
cd ..
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

---

## 7. Health checks and smoke tests

| Check | Command | Expected |
|---|---|---|
| API liveness | `curl /api/health` | `status = ok` |
| Result status | `curl /api/overview` | `ready = 5` |
| Hive data | `curl /api/hive/summary` | 9 queries |
| Kafka data | `curl /api/kafka/summary` | 2,000 events |
| Flink data | `curl /api/flink/summary` | 60-second windows |
| MongoDB data | `curl /api/mongo/catalogue/summary` | 300 inserts |
| Cloud data | `curl /api/analytics/summary` | 10,000 requests |

Health checks must not mutate state. They are safe to run repeatedly.

---

## 8. CORS checklist

- [ ] `CORS_ORIGINS` contains the exact Vercel origin.
- [ ] No trailing slash in the origin.
- [ ] Local origins were not removed if local development still matters.
- [ ] `allow_credentials` remains `false`; the API uses no cookies.
- [ ] The API is reached over HTTPS in production.

---

## 9. Security and limitations

- The API is intentionally read-only and exposes only committed synthetic data.
- There is no authentication because there are no user accounts or writes.
- Kafka and MongoDB are not hosted; the hosted API does not connect to them.
- Render/Vercel free tiers are demonstrations, not production SLAs.
- Deployment is not claimed until the health endpoint and dashboard are verified
  against the real public URLs.
- Never commit `.env`, platform tokens or service credentials.

---

## 10. Rollback

1. In Vercel, redeploy the previous successful deployment.
2. In Render, roll back to the previous deploy from the service events page.
3. If the schema or API contract changed, redeploy the frontend and backend
   together.
4. Confirm `/api/health` and the five activity pages after rollback.
