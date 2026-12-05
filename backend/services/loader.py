"""
Result loader: reads the JSON/CSV artefacts produced by the five activities
and exposes them to the FastAPI layer with graceful fallbacks (so the
dashboard still boots before any activity has been executed).
"""

from __future__ import annotations

import csv
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

try:  # package import: backend.services.loader
    from ..config import (
        ANALYTICS_RESULTS,
        EVIDENCE_STATUS,
        FLINK_RESULTS,
        HIVE_RESULTS,
        KAFKA_RESULTS,
        MONGO_RESULTS,
        PRODUCT_CATALOGUE_RESULTS,
    )
except ImportError:  # direct import: services.loader from the backend folder
    from config import (
        ANALYTICS_RESULTS,
        EVIDENCE_STATUS,
        FLINK_RESULTS,
        HIVE_RESULTS,
        KAFKA_RESULTS,
        MONGO_RESULTS,
        PRODUCT_CATALOGUE_RESULTS,
    )


def json_default(value: Any) -> Any:
    """Serialise types that the SQL/NoSQL drivers return (Decimal, date...)."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def load_json(path: Path) -> dict | None:
    """Read a results file; return None when it does not exist yet."""
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return None


def missing_result(path: Path, activity: str) -> dict:
    """Placeholder document used when an activity has not been run yet."""
    return {
        "activity": activity,
        "status": "not_run",
        "message": (
            f"No results found at {path}. "
            f"Run the activity first (see the README of {activity})."
        ),
        "mode": "UNKNOWN",
        "mode_detail": "Activity has not been executed yet.",
    }


def read_csv_rows(path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    """Read a results CSV into a list of dicts."""
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    if limit is not None:
        rows = rows[:limit]
    return [{k: _coerce(v) for k, v in row.items()} for row in rows]


def _coerce(value: str) -> Any:
    """Turn CSV strings back into numbers when possible (for charts)."""
    if value is None:
        return None
    text = value.strip()
    if text == "":
        return text
    try:
        if text.lstrip("-").isdigit():
            return int(text)
        return float(text)
    except ValueError:
        return value


# ---------------------------------------------------------------------------
# Activity accessors
# ---------------------------------------------------------------------------
def hive_results() -> dict:
    return load_json(HIVE_RESULTS) or missing_result(HIVE_RESULTS, "Activity_1_Hive")


def kafka_results() -> dict:
    return load_json(KAFKA_RESULTS) or missing_result(KAFKA_RESULTS, "Activity_2_Kafka")


def flink_results() -> dict:
    return load_json(FLINK_RESULTS) or missing_result(FLINK_RESULTS, "Activity_3_Flink")


def mongo_results() -> dict:
    return load_json(MONGO_RESULTS) or missing_result(MONGO_RESULTS, "Activity_4_MongoDB")


def product_catalogue_results() -> dict:
    return load_json(PRODUCT_CATALOGUE_RESULTS) or missing_result(
        PRODUCT_CATALOGUE_RESULTS, "Activity_4_ECommerce_Product_Catalogue"
    )


def analytics_results() -> dict:
    return load_json(ANALYTICS_RESULTS) or missing_result(
        ANALYTICS_RESULTS, "Activity_5_Cloud_Analytics"
    )


def _evidence_meta() -> dict:
    """Return the evidence timestamp and selected run IDs, when available."""
    status = load_json(EVIDENCE_STATUS) or {}
    activities = status.get("activities", {})
    runs = {
        str(meta.get("short_title") or key): meta.get("run_id")
        for key, meta in activities.items()
        if isinstance(meta, dict) and meta.get("run_id")
    }
    finished = [
        str(meta.get("finished_at"))
        for meta in activities.values()
        if isinstance(meta, dict) and meta.get("finished_at")
    ]
    return {
        "data_as_of": max(finished) if finished else None,
        "runs": runs,
    }


def overview() -> dict:
    """Compact status of the whole pipeline for the landing page."""
    docs = {
        "hive": hive_results(),
        "kafka": kafka_results(),
        "flink": flink_results(),
        "mongo": product_catalogue_results(),
        "analytics": analytics_results(),
    }
    activities = []
    for key, doc in docs.items():
        activities.append(
            {
                "key": key,
                "activity": doc.get("activity", key),
                "mode": doc.get("mode", "UNKNOWN"),
                "mode_detail": doc.get("mode_detail", ""),
                "status": doc.get("status", "ok"),
                "headline": doc.get("headline", _headline(key, doc)),
            }
        )
    simulated = sum(1 for a in activities if "SIMULAT" in str(a["mode"]).upper())
    ready = sum(1 for a in activities if a["status"] != "not_run")
    real = sum(
        1 for a in activities
        if str(a["mode"]).upper().startswith("REAL") and a["status"] != "not_run"
    )
    evidence = _evidence_meta()
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "loaded_at": datetime.now().isoformat(timespec="seconds"),
        "data_as_of": evidence.get("data_as_of"),
        "runs": evidence.get("runs", {}),
        "source": "stored_result_json",
        "activities": activities,
        "summary": {
            "total": len(activities),
            "ready": ready,
            "simulated": simulated,
            "real": real,
        },
    }


def _headline(key: str, doc: dict) -> str:
    """One-line KPI pulled from each activity's document."""
    try:
        if key == "hive":
            q = doc.get("queries", [])
            return f"{len(q)} HiveQL queries executed"
        if key == "kafka":
            p = doc.get("producer", {})
            return f"{p.get('events_published', 0)} events streamed"
        if key == "flink":
            return f"{doc.get('stream', {}).get('events_processed', 0)} vitals processed"
        if key == "mongo":
            return f"{doc.get('operations', {}).get('inserted', 0)} documents inserted"
        if key == "analytics":
            return f"{doc.get('totals', {}).get('requests', 0)} log lines analysed"
    except Exception:  # pragma: no cover - defensive
        return ""
    return ""
