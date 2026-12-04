"""
Shared pytest fixtures: project paths + FastAPI test client.
Run from the project root:

    .venv/bin/python -m pytest tests/ -v
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"

# Make backend modules importable (config, routers, services)
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Make activity modules importable (hive_simulator, traffic_simulator, ...)
for activity in ("Activity_1_Hive/src", "Activity_2_Kafka", "Activity_3_Flink",
                 "Activity_4_MongoDB", "Activity_5_Cloud_Analytics"):
    path = str(PROJECT_ROOT / activity)
    if path not in sys.path:
        sys.path.insert(0, path)


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def client():
    """FastAPI TestClient (ASGI) - no server needed."""
    from fastapi.testclient import TestClient

    from main import app

    with TestClient(app) as test_client:
        yield test_client
