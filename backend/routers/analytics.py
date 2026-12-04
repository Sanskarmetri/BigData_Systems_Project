"""Activity 5 - Cloud log analytics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

try:
    from ..services.loader import analytics_results
except ImportError:
    from services.loader import analytics_results

router = APIRouter()


@router.get("")
def full_results() -> dict:
    """Complete log-analytics report (KPIs, distributions, MapReduce stats)."""
    return analytics_results()


@router.get("/summary")
def summary() -> dict:
    doc = analytics_results()
    if doc.get("status") == "not_run":
        return doc
    return {
        "activity": doc.get("activity"),
        "mode": doc.get("mode"),
        "mode_detail": doc.get("mode_detail"),
        "dataset": doc.get("dataset"),
        "totals": doc.get("totals"),
        "mapreduce": doc.get("mapreduce"),
        "headline": doc.get("headline"),
    }


@router.get("/top-pages")
def top_pages(limit: int = 10) -> list[dict]:
    rows = analytics_results().get("top_pages", [])
    return rows[: max(1, min(limit, 100))]


@router.get("/hourly")
def hourly() -> list[dict]:
    return analytics_results().get("hourly_traffic", [])


@router.get("/status")
def status() -> list[dict]:
    return analytics_results().get("status_distribution", [])


@router.get("/mapreduce")
def mapreduce() -> dict:
    return analytics_results().get("mapreduce", {})


@router.get("/chart/{chart}")
def chart(chart: str) -> list[dict]:
    doc = analytics_results()
    mapping = {
        "hourly": "hourly_traffic",
        "status": "status_distribution",
        "top_pages": "top_pages",
        "top_ips": "top_ips",
        "user_agents": "user_agents",
    }
    if chart not in mapping:
        raise HTTPException(status_code=404, detail=f"Unknown chart '{chart}'")
    return doc.get(mapping[chart], [])
