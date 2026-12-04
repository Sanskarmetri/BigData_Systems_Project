"""Activity 2 - Kafka traffic stream endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

try:
    from ..services.loader import kafka_results
except ImportError:
    from services.loader import kafka_results

router = APIRouter()


@router.get("")
def full_results() -> dict:
    """Complete stream report (producer/consumer stats, windows, segments)."""
    return kafka_results()


@router.get("/summary")
def summary() -> dict:
    doc = kafka_results()
    if doc.get("status") == "not_run":
        return doc
    return {
        "activity": doc.get("activity"),
        "mode": doc.get("mode"),
        "mode_detail": doc.get("mode_detail"),
        "broker": doc.get("broker"),
        "topic": doc.get("topic"),
        "producer": doc.get("producer"),
        "consumer": doc.get("consumer"),
        "headline": doc.get("headline"),
    }


@router.get("/windows")
def windows() -> list[dict]:
    """Time-window aggregates produced by the consumer."""
    return kafka_results().get("windows", [])


@router.get("/segments")
def segments() -> list[dict]:
    """Per-road-segment aggregates."""
    return kafka_results().get("segment_stats", [])


@router.get("/incidents")
def incidents() -> list[dict]:
    """Congestion / incident events detected in the stream."""
    return kafka_results().get("incidents", [])


@router.get("/chart/{chart}")
def chart(chart: str) -> list[dict]:
    mapping = {"windows": "windows", "segments": "segment_stats"}
    if chart not in mapping:
        raise HTTPException(
            status_code=404, detail=f"Unknown chart '{chart}'. Use: windows | segments"
        )
    return kafka_results().get(mapping[chart], [])
