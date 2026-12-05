# Setup Guide (macOS)

This guide sets up the project from a fresh clone on macOS. The same commands
work on Linux with minor path differences.

---

## 1. Prerequisites

| Tool | Minimum | Notes |
|---|---|---|
| Python | 3.10+ | Tested with Python 3.13 |
| Node.js | 18+ | Tested with Node 26 and npm 11 |
| Docker Desktop | Optional | Required only for the real Kafka and MongoDB runs |
| Git | Any recent version | For cloning and version control |

Check the installed versions:

```bash
python3 --version
node --version
npm --version
docker --version
```

---

## 2. Clone the repository

```bash
git clone https://github.com/Sanskarmetri/BigData_Systems_Project.git
cd BigData_Systems_Project
```

If you already have the project folder, simply open a terminal in it:

```bash
cd ~/Documents/BigData_Systems_Project
```

---

## 3. Create the Python environment

All five activities and the backend share one virtual environment at the
repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

`requirements.txt` includes the backend, the activity dependencies and the
report-generation libraries.

If you only need the backend dependencies, use:

```bash
python -m pip install -r backend/requirements.txt
```

---

## 4. Optional local configuration

The project runs without a `.env` file. To override defaults, copy the template:

```bash
cp .env.example .env
```

Useful variables:

```dotenv
API_HOST=127.0.0.1
API_PORT=8000
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
USE_REAL_SERVICES=true
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
MONGO_URI=mongodb://localhost:27017
```

**Never commit `.env`.** It is already listed in `.gitignore`. The repository
only contains `.env.example`, which has no credentials.

---

## 5. Start the real services with Docker

Docker Desktop must be running.

```bash
docker compose up -d kafka mongo
docker compose ps
```

Expected containers:

```text
bdp-kafka    apache/kafka:3.9.0    Up (healthy)
bdp-mongo    mongo:7.0             Up (healthy)
```

The optional `bigdata` profile adds Flink and Trino containers, but the
submitted activities do not require them:

```bash
docker compose --profile bigdata up -d
```

Stop the services:

```bash
docker compose down          # keep MongoDB volume
docker compose down -v       # also delete the MongoDB volume
```

---

## 6. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

`node_modules/` is intentionally excluded from Git.

---

## 7. Start the backend

From the repository root, with the virtual environment active:

```bash
API_HOST=127.0.0.1 API_PORT=8000 python -m uvicorn backend.main:app \
  --reload --host 127.0.0.1 --port 8000
```

Verify:

```bash
curl http://127.0.0.1:8000/api/health
curl http://127.0.0.1:8000/api/overview
```

OpenAPI documentation: <http://127.0.0.1:8000/docs>

---

## 8. Start the frontend

In a second terminal:

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open <http://127.0.0.1:5173>. The Vite dev server proxies `/api` to the FastAPI
backend.

---

## 9. Run the tests

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

Expected result on the submitted project:

```text
30 passed
```

The tests cover:

- activity result artefacts and benchmark values;
- API endpoints and `not_run` handling;
- mode disclosure and report consistency.

---

## 10. Build the production frontend (optional)

```bash
cd frontend
npm ci
npm run build
cd ..
```

The build output goes to `frontend/dist/`, which FastAPI can serve directly.
It is excluded from Git because it is generated.

For a hosted frontend, set the production API URL before building:

```bash
cd frontend
VITE_API_BASE_URL=https://your-api-host/api npm run build
```

The local development server does not need this variable because Vite proxies
`/api` to `127.0.0.1:8000`. See [deployment.md](deployment.md) for the Vercel and
Render configuration.

---

## 11. Troubleshooting

### `python: command not found`

Use `python3` to create the environment, then activate it:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Kafka is not reachable

```bash
docker compose up -d kafka
docker compose logs --tail=50 kafka
```

Activity 2 requires the broker for a real run. Without it, the producer fails
honestly instead of pretending to use Kafka.

### MongoDB is not reachable

```bash
docker compose up -d mongo
docker compose logs --tail=50 mongo
```

A local `mongod` on `127.0.0.1:27017` also works.

### Port already in use

```bash
lsof -i :8000
lsof -i :5173
```

Use `API_PORT=8001` or stop the process using the port.

### `ModuleNotFoundError`

Activate the virtual environment and reinstall:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Frontend shows “Could not load data”

- confirm the backend is running on port 8000;
- confirm the five activity result JSONs exist;
- run the activities first (see `execution_guide.md`).

---

## 12. Clean shutdown

```bash
pkill -f "uvicorn backend.main:app" || true
pkill -f vite || true
docker compose down
```
