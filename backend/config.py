"""
Central configuration for the Big Data Systems dashboard backend.

Every path is resolved from this file's location, so the backend works from
any working directory on macOS (Apple Silicon included).
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")

# Result files produced by the five activities
HIVE_RESULTS = PROJECT_ROOT / "Activity_1_Hive" / "results" / "hive_results.json"
KAFKA_RESULTS = PROJECT_ROOT / "Activity_2_Kafka" / "results" / "stream_results.json"
FLINK_RESULTS = PROJECT_ROOT / "Activity_3_Flink" / "results" / "flink_results.json"
MONGO_RESULTS = PROJECT_ROOT / "Activity_4_MongoDB" / "results" / "mongo_results.json"
PRODUCT_CATALOGUE_RESULTS = PROJECT_ROOT / "Activity_4_MongoDB" / "results" / "product_catalogue_results.json"
ANALYTICS_RESULTS = PROJECT_ROOT / "Activity_5_Cloud_Analytics" / "results" / "analytics_results.json"
EVIDENCE_STATUS = PROJECT_ROOT / "evidence" / "execution_status.json"

HIVE_CSV_RESULTS_DIR = PROJECT_ROOT / "Activity_1_Hive" / "results"
KAFKA_CSV_RESULTS_DIR = PROJECT_ROOT / "Activity_2_Kafka" / "results"
FLINK_CSV_RESULTS_DIR = PROJECT_ROOT / "Activity_3_Flink" / "results"
MONGO_CSV_RESULTS_DIR = PROJECT_ROOT / "Activity_4_MongoDB" / "results"
ANALYTICS_CSV_RESULTS_DIR = PROJECT_ROOT / "Activity_5_Cloud_Analytics" / "results"

# Frontend static build (optional: the API can serve the built dashboard)
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

# ---------------------------------------------------------------------------
# Server settings
# ---------------------------------------------------------------------------
API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8000"))

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173,"
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]

# ---------------------------------------------------------------------------
# Service endpoints (used by the activities, not required for the dashboard)
# ---------------------------------------------------------------------------
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "hospital_db")
HIVE_HOST = os.getenv("HIVE_HOST", "")
HIVE_PORT = int(os.getenv("HIVE_PORT", "10000"))
FLINK_REST_URL = os.getenv("FLINK_REST_URL", "http://localhost:8081")

# When true the activities prefer a real service; otherwise they fall back to
# the clearly-labelled local simulation.
USE_REAL_SERVICES = os.getenv("USE_REAL_SERVICES", "false").lower() in {"1", "true", "yes"}


def activity_meta(name: str) -> dict:
    """Return generic metadata for an activity result document."""
    return {"activity": name, "project_root": str(PROJECT_ROOT)}
