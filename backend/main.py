"""
Big Data Systems dashboard - backend API (FastAPI).

Run from the project root with the shared environment:
    cd backend
    ../.venv/bin/python -m uvicorn main:app --port 8000
"""

from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

try:  # package import: uvicorn backend.main:app from the project root
    from .config import API_HOST, API_PORT, CORS_ORIGINS, FRONTEND_DIST
    from .routers import analytics, flink, hive, kafka, mongo
except ImportError:  # direct import: uvicorn main:app from the backend folder
    from config import API_HOST, API_PORT, CORS_ORIGINS, FRONTEND_DIST
    from routers import analytics, flink, hive, kafka, mongo

app = FastAPI(
    title="Big Data Systems Dashboard API",
    description=(
        "Reads the artefacts produced by the five activities "
        "(Hive, Kafka, Flink, MongoDB, Cloud Analytics) and serves them "
        "to the React dashboard."
    ),
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Activity routers -----------------------------------------------------------
app.include_router(hive.router, prefix="/api/hive", tags=["Activity 1 - Hive"])
app.include_router(kafka.router, prefix="/api/kafka", tags=["Activity 2 - Kafka"])
app.include_router(flink.router, prefix="/api/flink", tags=["Activity 3 - Flink"])
app.include_router(mongo.router, prefix="/api/mongo", tags=["Activity 4 - MongoDB"])
app.include_router(
    analytics.router, prefix="/api/analytics", tags=["Activity 5 - Cloud Analytics"]
)
# Alias used in the demo commands and report (/api/cloud).
app.include_router(
    analytics.router, prefix="/api/cloud", include_in_schema=False
)


@app.get("/api/health", tags=["System"])
def health() -> dict:
    """Liveness probe used by local checks and hosted-platform health checks."""
    return {
        "status": "ok",
        "service": "bigdata-systems-api",
        "version": app.version,
        "server_time": time.time(),
        "port": API_PORT,
    }


@app.get("/api/overview", tags=["System"])
def overview_route() -> dict:
    try:
        from .services.loader import overview
    except ImportError:
        from services.loader import overview
    return overview()


# Serve the built dashboard with an SPA fallback for deep links --------------
if FRONTEND_DIST.exists():

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        # API paths must keep returning JSON 404s; only real SPA deep links
        # should fall back to index.html.
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if candidate.is_file() and FRONTEND_DIST.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")


def main() -> None:  # pragma: no cover - manual entry point
    import uvicorn

    uvicorn.run(app, host=API_HOST, port=API_PORT)


if __name__ == "__main__":  # pragma: no cover
    main()
