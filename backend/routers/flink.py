"""Activity 3 - Flink patient monitoring endpoints."""

from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, HTTPException

try:
    from ..services.loader import flink_results
except ImportError:
    from services.loader import flink_results

router = APIRouter()


@router.get("")
def full_results() -> dict:
    """Complete Flink job report (windows, alerts, throughput)."""
    return flink_results()


@router.get("/summary")
def summary() -> dict:
    doc = flink_results()
    if doc.get("status") == "not_run":
        return doc
    return {
        "activity": doc.get("activity"),
        "mode": doc.get("mode"),
        "mode_detail": doc.get("mode_detail"),
        "job_name": doc.get("job_name"),
        "window": doc.get("window"),
        "stream": doc.get("stream"),
        "alert_counts": doc.get("alert_counts"),
        "headline": doc.get("headline"),
    }


@router.get("/alerts")
def alerts(severity: str | None = None) -> list[dict]:
    rows = flink_results().get("alerts", [])
    if severity:
        rows = [a for a in rows if str(a.get("severity", "")).lower() == severity.lower()]
    return rows


@router.get("/windows")
def windows(patient_id: str | None = None) -> list[dict]:
    rows = flink_results().get("window_stats", [])
    if patient_id:
        rows = [w for w in rows if w.get("patient_id") == patient_id]
    return rows


@router.get("/chart/{chart}")
def chart(chart: str) -> list[dict]:
    doc = flink_results()
    if chart == "alerts_by_type":
        counts = Counter(a.get("type", "unknown") for a in doc.get("alerts", []))
        return [{"type": k, "count": v} for k, v in counts.most_common()]
    if chart == "alerts_by_severity":
        counts = Counter(str(a.get("severity", "unknown")) for a in doc.get("alerts", []))
        return [{"severity": k, "count": v} for k, v in counts.most_common()]
    if chart == "windows":
        return doc.get("window_stats", [])
    raise HTTPException(
        status_code=404,
        detail="Unknown chart. Use: alerts_by_type | alerts_by_severity | windows",
    )
