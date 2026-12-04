"""E-commerce product catalogue document schema and deterministic generator.

Activity 4 of the assignment is an E-Commerce Product Catalogue.  This module
defines the document shape, an explicit validator and a seeded sample-data
builder so the MongoDB workload is reproducible.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

CATEGORIES = ["Electronics", "Home & Kitchen", "Fashion", "Sports", "Beauty", "Books"]
BRANDS = ["Aurora", "Nimbus", "Vertex", "Solstice", "Orbit", "Cedar"]
WAREHOUSES = ["BLR-WH1", "DEL-WH2", "MUM-WH3", "HYD-WH4"]
STATUSES = ["active", "draft", "archived"]
TAGS = ["new", "bestseller", "discount", "seasonal", "eco", "premium"]

PRODUCT_NAMES = {
    "Electronics": ["Wireless Headphones", "Bluetooth Speaker", "Smart Watch", "USB-C Hub",
                    "4K Webcam", "Portable SSD", "Mechanical Keyboard", "Gaming Mouse"],
    "Home & Kitchen": ["Ceramic Mug Set", "Air Fryer", "Storage Jars", "Desk Lamp",
                       "Non-stick Pan", "Cutting Board", "Vacuum Flask", "Bedding Set"],
    "Fashion": ["Cotton T-Shirt", "Denim Jacket", "Running Shoes", "Leather Wallet",
                "Wool Scarf", "Sunglasses", "Canvas Backpack", "Formal Shirt"],
    "Sports": ["Yoga Mat", "Dumbbell Set", "Cycling Helmet", "Jump Rope",
               "Training Bottle", "Resistance Bands", "Football", "Tennis Racket"],
    "Beauty": ["Face Serum", "Sunscreen SPF 50", "Shampoo", "Lip Balm",
               "Moisturizer", "Hair Oil", "Face Mask", "Body Lotion"],
    "Books": ["Data Systems Handbook", "Python Cookbook", "Design Patterns",
              "Clean Architecture", "Statistics Essentials", "Cloud Computing",
              "Deep Learning", "SQL in Practice"],
}


def validate(doc: dict) -> list[str]:
    """Return a list of validation errors (empty list means the document is valid)."""
    errors: list[str] = []
    required = ("sku", "name", "category", "brand", "price", "stock", "rating",
                "tags", "status", "warehouse", "added_on")
    for field in required:
        if field not in doc:
            errors.append(f"missing:{field}")
    if "sku" in doc and (not isinstance(doc["sku"], str) or not doc["sku"].startswith("SKU-")):
        errors.append("sku:must match SKU-####")
    if "category" in doc and doc["category"] not in CATEGORIES:
        errors.append("category:unknown")
    if "brand" in doc and doc["brand"] not in BRANDS:
        errors.append("brand:unknown")
    if "status" in doc and doc["status"] not in STATUSES:
        errors.append("status:unknown")
    if "warehouse" in doc and doc["warehouse"] not in WAREHOUSES:
        errors.append("warehouse:unknown")
    for field in ("price", "stock", "rating", "reviews"):
        if field in doc and not isinstance(doc[field], (int, float)):
            errors.append(f"{field}:must be numeric")
    if isinstance(doc.get("price"), (int, float)) and doc["price"] <= 0:
        errors.append("price:must be positive")
    if isinstance(doc.get("stock"), (int, float)) and doc["stock"] < 0:
        errors.append("stock:must be non-negative")
    if isinstance(doc.get("rating"), (int, float)) and not 0 <= doc["rating"] <= 5:
        errors.append("rating:must be in [0,5]")
    if "tags" in doc and (not isinstance(doc["tags"], list)
                          or not all(isinstance(t, str) for t in doc["tags"])):
        errors.append("tags:must be a list of strings")
    return errors


def build_products(count: int = 300, seed: int = 24) -> list[dict]:
    """Build deterministic catalogue documents (seed 24)."""
    rng = random.Random(seed)
    docs: list[dict] = []
    base = date(2026, 1, 1)
    for i in range(1, count + 1):
        category = rng.choice(CATEGORIES)
        brand = rng.choice(BRANDS)
        name = rng.choice(PRODUCT_NAMES[category])
        price = round(rng.uniform(199, 24999), 2)
        docs.append({
            "sku": f"SKU-{i:04d}",
            "name": f"{brand} {name}",
            "category": category,
            "brand": brand,
            "price": price,
            "stock": rng.randint(0, 250),
            "rating": round(rng.uniform(2.8, 5.0), 1),
            "reviews": rng.randint(0, 1200),
            "tags": rng.sample(TAGS, rng.randint(1, 3)),
            "status": rng.choices(STATUSES, weights=[0.82, 0.12, 0.06])[0],
            "warehouse": rng.choice(WAREHOUSES),
            "added_on": (base + timedelta(days=rng.randint(0, 300))).isoformat(),
        })
    return docs
