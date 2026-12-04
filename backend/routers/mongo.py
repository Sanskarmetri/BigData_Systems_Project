"""Activity 4 - MongoDB records endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

try:
    from ..services.loader import mongo_results, product_catalogue_results
except ImportError:
    from services.loader import mongo_results, product_catalogue_results

router = APIRouter()


@router.get("")
def full_results() -> dict:
    """Complete CRUD/aggregation report for the MongoDB activity."""
    return mongo_results()


@router.get("/summary")
def summary() -> dict:
    doc = mongo_results()
    if doc.get("status") == "not_run":
        return doc
    return {
        "activity": doc.get("activity"),
        "mode": doc.get("mode"),
        "mode_detail": doc.get("mode_detail"),
        "engine": doc.get("engine"),
        "database": doc.get("database"),
        "collection": doc.get("collection"),
        "operations": doc.get("operations"),
        "indexes": doc.get("indexes"),
        "headline": doc.get("headline"),
    }


@router.get("/operations")
def operations() -> dict:
    return mongo_results().get("operations", {})


@router.get("/aggregations")
def aggregations() -> list[dict]:
    return mongo_results().get("aggregations", [])


@router.get("/documents")
def documents(limit: int = 50) -> list[dict]:
    doc = mongo_results()
    docs = doc.get("sample_documents", [])
    return docs[: max(1, min(limit, 500))]


@router.get("/catalogue")
def catalogue() -> dict:
    """E-Commerce Product Catalogue workload (the submitted Activity 4)."""
    return product_catalogue_results()


@router.get("/catalogue/summary")
def catalogue_summary() -> dict:
    doc = product_catalogue_results()
    if doc.get("status") == "not_run":
        return doc
    return {
        "activity": doc.get("activity"),
        "mode": doc.get("mode"),
        "mode_detail": doc.get("mode_detail"),
        "engine": doc.get("engine"),
        "database": doc.get("database"),
        "collection": doc.get("collection"),
        "operations": doc.get("operations"),
        "headline": doc.get("headline"),
    }


@router.get("/catalogue/aggregations")
def catalogue_aggregations() -> dict:
    return product_catalogue_results().get("aggregations", {})


@router.get("/catalogue/chart/{chart}")
def catalogue_chart(chart: str) -> list[dict]:
    aggs = product_catalogue_results().get("aggregations", {})
    key_map = {
        "category": "avg_price_and_reviews_by_category",
        "brand": "inventory_by_brand",
        "warehouse": "warehouse_distribution",
        "price_bands": "products_by_price_band",
    }
    if chart not in key_map:
        raise HTTPException(
            status_code=404,
            detail="Unknown chart. Use: category | brand | warehouse | price_bands",
        )
    return aggs.get(key_map[chart], {}).get("rows", [])


@router.get("/chart/{chart}")
def chart(chart: str) -> list[dict]:
    doc = mongo_results()
    aggs = {a.get("name"): a.get("rows", []) for a in doc.get("aggregations", [])}
    if chart == "ward":
        return aggs.get("Average length of stay by ward", [])
    if chart == "diagnosis":
        return aggs.get("Patients per diagnosis", [])
    if chart == "age_bands":
        return aggs.get("Patients per age band", [])
    raise HTTPException(
        status_code=404, detail="Unknown chart. Use: ward | diagnosis | age_bands"
    )
