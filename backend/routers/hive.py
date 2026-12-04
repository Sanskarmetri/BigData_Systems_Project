"""Activity 1 - Hive sales analysis endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

try:
    from ..services.loader import hive_results
except ImportError:
    from services.loader import hive_results

router = APIRouter()


@router.get("")
def full_results() -> dict:
    """Complete Hive execution report (queries, SQL, rows, timings)."""
    return hive_results()


@router.get("/summary")
def summary() -> dict:
    doc = hive_results()
    if doc.get("status") == "not_run":
        return doc
    return {
        "activity": doc.get("activity"),
        "mode": doc.get("mode"),
        "mode_detail": doc.get("mode_detail"),
        "engine": doc.get("engine"),
        "generated_at": doc.get("generated_at"),
        "dataset": doc.get("dataset"),
        "timings": doc.get("timings"),
        "query_count": len(doc.get("queries", [])),
        "headline": doc.get("headline"),
    }


@router.get("/queries")
def queries() -> list[dict]:
    """List of executed HiveQL statements with their result rows."""
    doc = hive_results()
    return doc.get("queries", [])


@router.get("/queries/{query_id}")
def query_by_id(query_id: str) -> dict:
    doc = hive_results()
    for query in doc.get("queries", []):
        if query.get("id") == query_id:
            return query
    raise HTTPException(status_code=404, detail=f"Query {query_id} not found")


@router.get("/chart/{chart}")
def chart(chart: str) -> list[dict]:
    """
    Pre-shaped series for the frontend charts:
      category  -> revenue by product category
      monthly   -> revenue by month
      region    -> revenue by region
      channel   -> revenue by sales channel
    """
    doc = hive_results()
    queries = {q.get("id"): q for q in doc.get("queries", [])}

    mapping = {
        "category": "Q1",
        "monthly": "Q2",
        "region": "Q4",
        "channel": "Q7",
    }
    if chart not in mapping:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown chart '{chart}'. Available: {', '.join(mapping)}",
        )

    query = queries.get(mapping[chart])
    if query is None:
        return []
    columns = query.get("columns", [])
    return [dict(zip(columns, row)) for row in query.get("rows", [])]
